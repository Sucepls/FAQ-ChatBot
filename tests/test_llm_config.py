import pytest

from src.chatbot import FAQChatbot


def test_resolve_llm_config_local_ollama_without_api_key() -> None:
    base_url, api_key, model = FAQChatbot._resolve_llm_config(
        {"base_url": "http://localhost:11434/v1", "api_key": "", "model": "qwen3:4b"}
    )
    assert base_url == "http://localhost:11434/v1"
    assert api_key == "ollama"
    assert model == "qwen3:4b"


def test_resolve_llm_config_non_local_without_api_key_raises() -> None:
    with pytest.raises(RuntimeError):
        FAQChatbot._resolve_llm_config({"base_url": "https://example.com/v1", "api_key": "", "model": "x"})
