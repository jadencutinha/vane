from __future__ import annotations

import pytest

from vane.config import LIVE_BASE_URL, PAPER_BASE_URL, Settings, get_settings


def test_defaults_to_paper() -> None:
    settings = Settings(alpaca_api_key="key", alpaca_secret_key="secret")
    assert settings.alpaca_paper is True
    assert settings.alpaca_base_url == PAPER_BASE_URL


def test_live_base_url_when_not_paper() -> None:
    settings = Settings(alpaca_api_key="key", alpaca_secret_key="secret", alpaca_paper=False)
    assert settings.alpaca_base_url == LIVE_BASE_URL


def test_secrets_are_masked_in_repr() -> None:
    settings = Settings(alpaca_api_key="supersecretkey", alpaca_secret_key="secret")
    assert "supersecretkey" not in repr(settings)
    assert settings.alpaca_api_key.get_secret_value() == "supersecretkey"


def test_accepts_alpaca_standard_env_names(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APCA_API_KEY_ID", "from-alpaca-env")
    monkeypatch.setenv("APCA_API_SECRET_KEY", "secret-from-env")
    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    settings = Settings()
    assert settings.alpaca_api_key.get_secret_value() == "from-alpaca-env"


def test_get_settings_is_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALPACA_API_KEY", "k")
    monkeypatch.setenv("ALPACA_SECRET_KEY", "s")
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second
    get_settings.cache_clear()
