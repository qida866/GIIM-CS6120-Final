"""交互创建本地演示凭据；不把密码写入命令行或日志。"""

import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import secrets


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--role", choices=["viewer", "reviewer", "owner"], default="viewer")
    args = parser.parse_args()
    password = getpass.getpass("New password (at least 16 characters): ")
    if len(password) < 16 or password != getpass.getpass("Repeat password: "):
        raise ValueError("Password length or confirmation invalid")
    users = json.loads(args.file.read_text()) if args.file.exists() else {}
    if args.user in users:
        raise ValueError("User already exists; explicit credential rotation required")
    salt = secrets.token_hex(16)
    users[args.user] = {
        "salt": salt,
        "hash": hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200000).hex(),
        "role": args.role,
    }
    args.file.parent.mkdir(parents=True, exist_ok=True)
    temp = args.file.with_suffix(".tmp")
    with temp.open("x") as stream:
        os.chmod(temp, 0o600)
        json.dump(users, stream)
    temp.replace(args.file)
    print("Credential file updated; password not displayed.")


if __name__ == "__main__":
    main()
