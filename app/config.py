
import os
import certifi

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()

# SSL certificate configuration
ssl_cert = os.environ.get("SSL_CERT_FILE")



if not ssl_cert or not os.path.exists(ssl_cert):
    os.environ["SSL_CERT_FILE"] = certifi.where()


class Settings(BaseSettings):

    groq_api_key: str = ""
    pinecone_api_key: str = ""
    tavily_api_key: str = ""

    pinecone_index: str = "medical-agent-demo"

    groq_model: str = "openai/gpt-oss-20b"
    groq_chat_model: str = "openai/gpt-oss-20b"
    groq_vision_model: str = "qwen/qwen3.8-27b"

    groq_stt_model: str = "whisper-large-v3-turbo"
    groq_tts_model: str = "canopylabs/orpheus-v1-english"

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    api_token: str = ""

    allowed_origins: str = (
        "http://localhost:8000,"
        "http://127.0.0.1:8000"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        case_sensitive=False
    )


settings = Settings()
