import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EMBEDDING = "intfloat/multilingual-e5-small"
DEFAULT_EMBEDDING_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
load_dotenv(ROOT / ".env")


def env(name: str, default: str = "") -> str:
    return os.getenv(name, "").strip() or default


@dataclass(frozen=True)
class Settings:
    api_key: str = field(default_factory=lambda: env("OPENAI_API_KEY"), repr=False)
    base_url: str = field(default_factory=lambda: env("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    model: str = field(default_factory=lambda: env("OPENAI_MODEL"))
    json_mode: str = field(default_factory=lambda: env("OPENAI_JSON_MODE", "auto"))
    embedding_model: str = field(default_factory=lambda: env("EMBEDDING_MODEL", DEFAULT_EMBEDDING))
    embedding_revision: str = field(default_factory=lambda: env("EMBEDDING_REVISION"))
    embedding_prefix: str = field(default_factory=lambda: env("EMBEDDING_PREFIX", "auto"))
    embedding_cache: str = field(default_factory=lambda: env("EMBEDDING_CACHE", str(ROOT / ".cache" / "models")))
    vector_path: Path = field(default_factory=lambda: ROOT / env("VECTOR_DB", ".vectorstore/mindlens.sqlite3"))
    retrieval_mode: str = field(default_factory=lambda: env("RETRIEVAL_MODE", "basic"))
    dense_cutoff: float = field(default_factory=lambda: float(env("DENSE_MIN_SCORE", "0.77")))

    @property
    def provider_configured(self) -> bool:
        return bool(self.api_key and self.api_key != "replace_with_your_course_provided_key" and self.model)
