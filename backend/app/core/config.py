from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    # API Keys
    openai_api_key: str = ""
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True
    
    # Database
    chroma_persist_directory: str = "./data/chromadb"
    redis_url: str = "redis://localhost:6379"
    
    # CORS
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:3001"]
    
    # Vector Store Settings
    embedding_model: str = "text-embedding-3-small"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # LLM Settings
    llm_model: str = "gpt-4-turbo-preview"
    max_tokens: int = 2000
    temperature: float = 0.7
    
    # Shakespeare specific
    shakespeare_base_url: str = "https://shakespeare.mit.edu/"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()