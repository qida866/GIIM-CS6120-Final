"""正式协议冻结后拒绝提示或生成设置漂移。"""

import json
from pathlib import Path
import pytest
from src.event_lab.protocol import FIELDS, verify_protocol


def test_protocol_refuses_drift(tmp_path: Path) -> None:
    config = {key: "frozen-value" for key in FIELDS}
    path = tmp_path / "protocol.json"
    path.write_text(json.dumps({"configuration": config}))
    assert len(verify_protocol(config, path)) == 64
    for key in FIELDS:
        with pytest.raises(ValueError, match="protocol changed"):
            verify_protocol(dict(config, **{key: "changed"}), path)
