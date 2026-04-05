# made by murari ambati
"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "screenroute"
    postgres_user: str = "screenroute"
    postgres_password: str = "changeme_in_production"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    secret_key: str = "changeme_generate_a_random_key"
    cors_origins: str = "http://localhost:3000"

    # FHIR
    fhir_server_url: str = "http://localhost:8080/fhir"
    fhir_client_id: str = "screenroute"
    fhir_client_secret: str = "changeme"

    # DICOM / Orthanc
    orthanc_url: str = "http://localhost:8042"
    orthanc_username: str = "orthanc"
    orthanc_password: str = "changeme"
    orthanc_dicom_port: int = 4242

    # ML
    model_registry_path: str = "./ml/checkpoints"
    device: str = "cpu"
    torch_num_threads: int = 4

    # LLM
    llm_provider: str = "local"
    llm_model_name: str = "meta-llama/Meta-Llama-3-8B-Instruct"
    llm_api_key: str = ""

    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    model_config = {"env_file": ".env", "case_sensitive": False, "extra": "ignore"}


settings = Settings()
