from app.workers.ai_tasks import process_ai_placeholder
from app.workers.email_tasks import send_email_placeholder
from app.workers.settings import get_arq_redis_settings


class WorkerSettings:
    redis_settings = get_arq_redis_settings()
    functions = [process_ai_placeholder, send_email_placeholder]
