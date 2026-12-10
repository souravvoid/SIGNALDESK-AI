"""Provider selection (OpenRouter / NVIDIA / mock) — offline, dummy keys."""

import pytest

from app.core.config import settings
from app.signaldesk import agents


@pytest.fixture(autouse=True)
def _clean_settings(monkeypatch):
    monkeypatch.setattr(settings, "SIGNALDESK_MOCK", False)
    monkeypatch.setattr(settings, "SIGNALDESK_PROVIDER", "auto")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", None)
    monkeypatch.setattr(settings, "NVIDIA_API_KEY", None)
    yield


def test_auto_no_keys_is_mock():
    assert agents.active_provider() == "mock"
    assert agents.is_mock_mode()
    assert agents.active_model_id() is None


def test_auto_openrouter_key(monkeypatch):
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "dummy-or-key")
    assert agents.active_provider() == "openrouter"
    assert not agents.is_mock_mode()


def test_auto_nvidia_key(monkeypatch):
    monkeypatch.setattr(settings, "NVIDIA_API_KEY", "dummy-nvidia-key")
    assert agents.active_provider() == "nvidia"


def test_explicit_openrouter_with_key(monkeypatch):
    monkeypatch.setattr(settings, "SIGNALDESK_PROVIDER", "openrouter")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "dummy-or-key")
    assert agents.active_provider() == "openrouter"
    assert agents.active_model_id() == settings.SIGNALDESK_MODEL


def test_explicit_provider_without_its_key_falls_back_mock(monkeypatch):
    monkeypatch.setattr(settings, "SIGNALDESK_PROVIDER", "nvidia")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "dummy-or-key")
    assert agents.active_provider() == "mock"


def test_mock_flag_wins(monkeypatch):
    monkeypatch.setattr(settings, "SIGNALDESK_MOCK", True)
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "dummy-or-key")
    assert agents.active_provider() == "mock"


def test_build_openrouter_model_offline(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy-or-key")
    model = agents.build_model(
        "openrouter", model_slug="meta/muse-ember-1.1:free"
    )
    assert type(model).__name__ == "ConcurrencyLimitedModel"


def test_build_nvidia_model_offline():
    model = agents.build_model(
        "nvidia",
        api_key="dummy-nvidia-key",
        model_slug="meta/llama-3.3-70b-instruct",
    )
    assert type(model).__name__ == "ConcurrencyLimitedModel"
