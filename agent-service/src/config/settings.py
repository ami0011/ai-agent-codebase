from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # LLM Provider Selection
    LLM_PROVIDER: str = "groq"  # Options: "azure_openai" or "groq"
    
    # Azure OpenAI Configuration (Required if LLM_PROVIDER=azure_openai)
    AZURE_OPENAI_API_KEY: Optional[str] = None
    AZURE_OPENAI_ENDPOINT: Optional[str] = None
    AZURE_OPENAI_DEPLOYMENT_NAME: str = "gpt-4"
    AZURE_OPENAI_API_VERSION: str = "2024-02-15-preview"
    
    # Groq Configuration (Required if LLM_PROVIDER=groq)
    GROQ_API_KEY: Optional[str] = None
    GROQ_API_URL: str = "https://api.groq.com/openai/v1"  # Base URL (LangChain appends /chat/completions)
    GROQ_MODEL_NAME: str = "llama-3.1-8b-instant"
    MODEL_NAME: Optional[str] = None  # Alias for GROQ_MODEL_NAME (backward compatibility)
    
    # MCP Server Configuration
    MCP_SERVER_URL: str = "http://localhost:3000"
    
    # LangSmith Configuration
    LANGCHAIN_API_KEY: Optional[str] = None
    LANGCHAIN_PROJECT: str = "payment-agent-system"
    LANGCHAIN_TRACING_V2: str = "true"
    
    # Logging Configuration
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/agent-service.log"
    
    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields in .env file


settings = Settings()

# Handle MODEL_NAME as alias for GROQ_MODEL_NAME (backward compatibility)
if settings.MODEL_NAME and not settings.GROQ_MODEL_NAME:
    settings.GROQ_MODEL_NAME = settings.MODEL_NAME

