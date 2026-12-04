from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    groq_api_key: str = ""
    groq_chat_model: str = "llama-3.3-70b-versatile"
    groq_vision_model: str = "meta-llama/llama-4-scout-17b-16e-instruct"
    groq_stt_model: str = "whisper-large-v3-turbo"
    groq_tts_model: str = "canopylabs/orpheus-v1-english"
    groq_tts_voice: str = "troy"

    pinecone_api_key: str = ""
    pinecone_index: str = "medical-kb"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    tavily_api_key: str = ""

    api_token: str = ""
    allowed_origins: str = "http://localhost:8501,http://127.0.0.1:8501"


settings = Settings()