from app.core.config import settings
from app.modules.system.schemas.common import HealthData


class SystemService:
    def get_health(self) -> HealthData:
        return HealthData(
            status="ok",
            app_name=settings.APP_NAME,
            version="0.1.0",
            environment=settings.ENV,
        )
