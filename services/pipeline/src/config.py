"""Global settings, read once from the environment (and the repo-root .env when run locally)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "ontology"
    db_user: str = "ontology"
    db_password: str = "ontology"

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "ontology-neo4j"

    jwt_secret: str = Field(min_length=32)
    jwt_ttl_minutes: int = 480
    jwt_issuer: str = "ontology-pipeline"

    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    gemini_chat_model: str = "gemini-3.8-flash"
    gemini_embed_model: str = "gemini-embedding-001"
    embed_dim: int = 768
    ner_provider: str = "spacy"  # spacy | gemini

    data_dir: Path = Path("/data/enron_maildir")
    mailparse_bin: str = "mailparse"
    case_service_url: str = "http://localhost:8002"
    cors_origins: str = "http://localhost:5173"
    log_level: str = "INFO"

    @property
    def db_conninfo(self) -> str:
        return (f"host={self.db_host} port={self.db_port} dbname={self.db_name} "
                f"user={self.db_user} password={self.db_password}")

    @property
    def llm_enabled(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def mailparse_path(self) -> str:
        p = Path(self.mailparse_bin)
        return str(p if p.is_absolute() or "/" not in self.mailparse_bin else REPO_ROOT / p)


@lru_cache
def get_settings() -> Settings:
    return Settings()
