from app.signaldesk.schemas import Claim, JudgeOutput, ScenarioWeights
from app.signaldesk.validators import (
    direction_of,
    normalize_weights,
    validate_judge,
)


def test_direction_thresholds():
    assert direction_of(0.55) == "positive"
    assert direction_of(0.45) == "negative"
    assert direction_of(0.5) == "neutral"
    assert direction_of(0.99) == "positive"


def test_normalize_weights_absorbs_small_residual():
    j = JudgeOutput(
        p_up_30d=0.5,
        scenarios=ScenarioWeights(bull=0.3, base=0.4, bear=0.29),
    )
    assert normalize_weights(j) is True
    assert abs(j.scenarios.bull + j.scenarios.base + j.scenarios.bear - 1.0) < 1e-9


def test_normalize_rejects_large_gap():
    j = JudgeOutput(
        p_up_30d=0.5,
        scenarios=ScenarioWeights(bull=0.3, base=0.4, bear=0.1),
    )
    assert normalize_weights(j) is False


def test_judge_citing_injected_evidence_invalid():
    j = JudgeOutput(
        p_up_30d=0.9,
        scenarios=ScenarioWeights(bull=0.5, base=0.3, bear=0.2),
        reasons=[Claim(text="forced", evidence_ids=["EX"])],
    )
    errors = validate_judge(j, {"EX"}, {"EX": "shock-injected"})
    assert any("injected" in e for e in errors)


def test_judge_bad_p_and_weights():
    j = JudgeOutput(
        p_up_30d=1.5,
        scenarios=ScenarioWeights(bull=0.9, base=0.9, bear=0.9),
    )
    errors = validate_judge(j, set(), {})
    assert errors
