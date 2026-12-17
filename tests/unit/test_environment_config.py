import os

from app import config, main
from app.adapters.llm.clients import FakeLLMClient
from app.adapters.llm.factory import create_llm_client


def test_project_env_loader_reads_file_without_overriding_process_values(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "LLM_PROVIDER=fake\nTEST_CONFIG_VALUE=from-file\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("TEST_CONFIG_VALUE", raising=False)

    config.load_project_env(env_file)

    assert os.environ["LLM_PROVIDER"] == "gemini"
    assert os.environ["TEST_CONFIG_VALUE"] == "from-file"


def test_factory_loads_project_env_and_keeps_fake_provider_offline(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("LLM_PROVIDER=fake\n", encoding="utf-8")
    monkeypatch.setattr(config, "PROJECT_ENV_FILE", env_file)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)

    assert isinstance(create_llm_client(), FakeLLMClient)


def test_smoke_test_loads_env_before_key_check(monkeypatch, capsys):
    from scripts import smoke_test_llm

    called = False

    def load_env():
        nonlocal called
        called = True

    monkeypatch.setattr(smoke_test_llm, "load_project_env", load_env)
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    assert smoke_test_llm.main() == 2
    assert called
    assert "LLM_API_KEY is not configured" in capsys.readouterr().out


def test_fastapi_engine_loads_environment_before_reading_config(monkeypatch):
    order = []
    expected_engine = object()

    def load_env():
        order.append("load")

    def build_engine():
        assert order == ["load"]
        order.append("build")
        return expected_engine

    monkeypatch.setattr(main, "load_project_env", load_env)
    monkeypatch.setattr(main, "build_engine", build_engine)

    assert main._build_configured_engine() is expected_engine
    assert order == ["load", "build"]
