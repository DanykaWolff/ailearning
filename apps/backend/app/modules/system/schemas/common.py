from pydantic import BaseModel, ConfigDict


class HealthData(BaseModel):
    status: str
    app_name: str
    version: str
    environment: str

    model_config = ConfigDict(from_attributes=True)
