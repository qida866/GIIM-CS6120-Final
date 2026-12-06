"""临时应用认证隧道：先验证应用权限，结束隧道后恢复本机配置。"""

import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time

from scripts.cs6120_tunnel_checks import (
    ROOT,
    PRIVATE,
    OVERRIDE,
    BASE,
    ORIGIN_PATTERN,
    preflight,
    protection_check,
    set_origin,
)


def atomic_write(path: Path, data: bytes) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(data)
    temporary.chmod(0o600)
    temporary.replace(path)


def restart(log: object) -> None:
    command = [
        "docker",
        "compose",
        "-p",
        "giim-event-lab",
        "-f",
        "compose.event-lab.yml",
        "-f",
        "compose.event-lab.cpu.yml",
        "-f",
        str(OVERRIDE),
        "--env-file",
        ".runs/event-lab-upgrade/compose.env",
        "up",
        "-d",
        "--no-deps",
        "--no-build",
        "--pull",
        "never",
        "--wait",
        "--wait-timeout",
        "120",
        "api",
    ]
    subprocess.run(command, cwd=ROOT, stdout=log, stderr=log, check=True)


def run(start: bool, verify: bool) -> None:
    os.umask(0o077)
    binary, emails, original = preflight()
    if not start and not verify:
        print("Preflight PASS. No tunnel started and no application configuration changed.")
        return
    lock = PRIVATE / "quick-tunnel-active"
    lock.mkdir()
    (lock / "original-override.json").write_bytes(original)
    process = None
    with (lock / "run.log").open("w") as log:
        try:
            atomic_write(
                OVERRIDE,
                json.dumps(set_origin(json.loads(original), "https://pending.invalid")).encode(),
            )
            restart(log)
            checks = protection_check()
            (PRIVATE / "acceptance/quick-tunnel-protection.json").write_text(
                json.dumps(checks, indent=2)
            )
            if not start:
                print("Protected application checks PASS; external access remains inactive.")
                return
            command = [str(binary), "tunnel", "--url", BASE, "--no-autoupdate"]
            for email in emails:
                command.extend(["--allowed-mail", email])
            process = subprocess.Popen(command, cwd=lock, stdout=log, stderr=log)
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline and process.poll() is None:
                match = re.search(ORIGIN_PATTERN, (lock / "run.log").read_text())
                if match:
                    origin = match.group()
                    atomic_write(
                        OVERRIDE, json.dumps(set_origin(json.loads(original), origin)).encode()
                    )
                    restart(log)
                    protection_check()
                    (lock / "url.txt").write_text(origin + "/cs6120\n")
                    print(origin + "/cs6120", flush=True)
                    print(
                        "GIIM application login required. Ctrl-C ends external access.",
                        flush=True,
                    )
                    while not (lock / "STOP").exists():
                        try:
                            process.wait(timeout=1)
                            return
                        except subprocess.TimeoutExpired:
                            pass
                    return
                time.sleep(1)
            raise RuntimeError("No temporary hostname received; inspect the private run log")
        finally:
            # 必须先结束隧道，才能恢复未公开的本机应用模式。
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            atomic_write(OVERRIDE, original)
            restart(log)
            archive = PRIVATE / ("quick-tunnel-" + time.strftime("%Y%m%d-%H%M%S"))
            lock.rename(archive)


def interrupted(signum: int, frame: object) -> None:
    raise KeyboardInterrupt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--start", action="store_true", help="Activate externally reachable access")
    modes.add_argument(
        "--verify-local", action="store_true", help="Verify protected mode, then restore"
    )
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, interrupted)
    try:
        run(args.start, args.verify_local)
    except KeyboardInterrupt:
        print("Stopped; review the private run log if local API restoration failed.")
