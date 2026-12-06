"""先描述事实再分类，避免输出先选标签后合理化；不编码演示答案。"""

from src.event_lab.instructions import SYSTEM, PROMPT_VERSION
from src.event_lab.schemas import Prediction


def test_action_first_schema_preserves_strict_contract() -> None:
    schema = Prediction.model_json_schema()
    assert list(schema["properties"])[:3] == ["explanation", "uncertainty", "prediction"]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {"prediction", "explanation", "citations", "uncertainty"}
    assert "Discovery" not in SYSTEM and "Taipei" not in SYSTEM
    assert "never call an article mislabeled" in SYSTEM
    assert PROMPT_VERSION == "action-before-label-v3"
