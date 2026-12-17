from pathlib import Path

import pytest

from kap_agent.config import Settings, load_settings


def test_defaults_when_env_is_empty():
    assert load_settings({}) == Settings()


def test_values_are_parsed_from_env():
    settings = load_settings(
        {
            "GEMINI_API_KEY": "secret",
            "GEMINI_MODEL": "some-model",
            "GEMINI_RPM": "4",
            "GEMINI_MAX_RETRIES": "2",
            "LLM_CACHE_DIR": "/tmp/x",
            "LLM_CACHE_ENABLED": "false",
        }
    )
    assert settings.gemini_api_key == "secret"
    assert settings.gemini_model == "some-model"
    assert settings.gemini_rpm == 4
    assert settings.gemini_max_retries == 2
    assert settings.llm_cache_dir == Path("/tmp/x")
    assert settings.llm_cache_enabled is False


def test_blank_values_fall_back_to_defaults():
    # .env.example ships with empty values; they must not break parsing.
    settings = load_settings({"GEMINI_MODEL": "", "GEMINI_RPM": ""})
    assert settings.gemini_model == Settings().gemini_model
    assert settings.gemini_rpm == Settings().gemini_rpm


def test_settings_are_immutable():
    with pytest.raises(AttributeError):
        Settings().gemini_rpm = 99  # type: ignore[misc]


def test_db_path_can_be_overridden():
    assert load_settings({"KAP_DB_PATH": "/tmp/x.db"}).db_path == Path("/tmp/x.db")
    assert load_settings({}).db_path == Path("data/processed/kap.db")
