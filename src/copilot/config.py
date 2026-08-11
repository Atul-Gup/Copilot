from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = ""

    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o-mini"

    data_dir: Path = Path("data")
    chroma_persist_dir: Path = Path("data/processed/chroma")
    chroma_collection: str = "support_docs"

    fixed_chunk_tokens: int = 400
    fixed_chunk_overlap: int = 50
    heading_max_chunk_tokens: int = 400

    dense_k: int = 20
    sparse_k: int = 20
    rrf_k: int = 60
    dense_weight: float = 1.0
    sparse_weight: float = 1.0
    rerank_candidates: int = 20
    final_k: int = 5

    no_answer_retrieval_threshold: float = 0.3

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def chunks_path(self) -> Path:
        return self.processed_dir / "chunks.jsonl"

    @property
    def bm25_index_path(self) -> Path:
        return self.processed_dir / "bm25_index.pkl"


settings = Settings()
