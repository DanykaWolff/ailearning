from app.clients.openai_client import OpenAIClient
from app.workers.settings import get_arq_redis_settings
from app.workers.worker import WorkerSettings


def test_openai_client_imports_without_api_key() -> None:
    client = OpenAIClient()

    assert client is not None


def test_arq_settings_use_configured_redis_database() -> None:
    redis_settings = get_arq_redis_settings()

    assert redis_settings.host == "172.18.0.240"
    assert redis_settings.port == 6379
    assert redis_settings.database == 44
    assert WorkerSettings.functions
