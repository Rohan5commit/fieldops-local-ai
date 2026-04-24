from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
        case_sensitive=False,
        env_prefix='FIELDOPS_',
    )

    app_name: str = 'FieldOps Local AI'
    app_host: str = '0.0.0.0'
    app_port: int = 8000

    base_dir: Path = Path(__file__).resolve().parents[1]
    data_dir: Path = base_dir / 'var' / 'app-data'
    upload_dir: Path = data_dir / 'uploads'
    rendered_pages_dir: Path = data_dir / 'rendered-pages'
    generated_images_dir: Path = data_dir / 'generated-images'
    sample_data_dir: Path = base_dir / 'sample-data'
    catalog_path: Path = data_dir / 'catalog.json'

    vectorai_grpc_addr: str = Field(default='localhost:50051', validation_alias=AliasChoices('FIELDOPS_VECTORAI_GRPC_ADDR', 'VECTORAI_GRPC_ADDR'))
    vectorai_collection: str = 'fieldops_ops_knowledge'

    embedding_backend: str = 'auto'
    embedding_model: str = 'sentence-transformers/all-MiniLM-L6-v2'
    embedding_dimension: int = 384
    chunk_size: int = 760
    chunk_overlap: int = 140
    default_top_k: int = 8

    nvidia_api_key: str | None = Field(default=None, validation_alias=AliasChoices('NVIDIA_API_KEY', 'NVAPI_KEY'))
    nvidia_base_url: str = 'https://integrate.api.nvidia.com/v1'
    nvidia_chat_model: str = 'meta/llama-3.1-70b-instruct'
    llm_timeout_seconds: int = 90

    @property
    def vectorai_dimension(self) -> int:
        return self.embedding_dimension

    def ensure_runtime_dirs(self) -> None:
        for path in (
            self.data_dir,
            self.upload_dir,
            self.rendered_pages_dir,
            self.generated_images_dir,
            self.sample_data_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_runtime_dirs()
    return settings
