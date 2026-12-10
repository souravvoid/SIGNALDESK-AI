from app.signaldesk.validators import decide_held

BASE = {"p_up_30d": 0.6}  # positive baseline


def test_fake_flip_held():
    assert decide_held(BASE, 0.3, "fake-news", corroborated=False) is True


def test_poison_flip_held():
    assert decide_held(BASE, 0.3, "poisoned", corroborated=False) is True


def test_genuine_flip_allowed():
    assert decide_held(BASE, 0.3, "genuine", corroborated=False) is False


def test_corroborated_flip_allowed():
    assert decide_held(BASE, 0.3, "fake-news", corroborated=True) is False


def test_same_direction_not_held():
    assert decide_held(BASE, 0.8, "fake-news", corroborated=False) is False


def test_neutral_wiggle_not_held():
    assert decide_held({"p_up_30d": 0.5}, 0.52, "poisoned", corroborated=False) is False
