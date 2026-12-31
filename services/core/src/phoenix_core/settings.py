from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "core"
    database_url: str = "postgresql://phoenix:phoenix-dev@localhost:5432/phoenix"
    kafka_brokers: str = "localhost:9092"
    s3_endpoint: str = "http://localhost:8333"
    s3_bucket: str = "phoenix-raw"
    s3_access_key: str = "phoenix"
    s3_secret_key: str = "phoenix-dev-secret"
    otel_exporter_otlp_endpoint: str | None = None


def get_settings() -> Settings:
    return Settings()
