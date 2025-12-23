import os
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from langchain_core.language_models import BaseChatModel
from .settings import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


def get_llm() -> BaseChatModel:
    """
    Get LLM instance based on LLM_PROVIDER setting.
    Supports both Azure OpenAI and Groq (OpenAI-compatible API).
    
    Returns:
        BaseChatModel instance configured with retries and streaming
    """
    # Setup LangSmith tracing
    if settings.LANGCHAIN_API_KEY:
        os.environ["LANGCHAIN_TRACING_V2"] = settings.LANGCHAIN_TRACING_V2
        os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
        os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY
        logger.info("langsmith_tracing_initialized", project=settings.LANGCHAIN_PROJECT, tracing_enabled=True)
    
    provider = settings.LLM_PROVIDER.lower()
    
    if provider == "groq":
        # Groq uses OpenAI-compatible API
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY must be set when LLM_PROVIDER=groq")
        
        llm = ChatOpenAI(
            base_url=settings.GROQ_API_URL,
            api_key=settings.GROQ_API_KEY,
            model_name=settings.GROQ_MODEL_NAME,
            streaming=True,
            max_retries=3,
            temperature=0.7,
        )
        
        logger.info(
            "llm_initialized",
            provider="groq",
            model=settings.GROQ_MODEL_NAME,
            base_url=settings.GROQ_API_URL,
            streaming=True,
            max_retries=3
        )
        
    elif provider == "azure_openai":
        # Azure OpenAI configuration
        if not settings.AZURE_OPENAI_API_KEY or not settings.AZURE_OPENAI_ENDPOINT:
            raise ValueError("AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT must be set when LLM_PROVIDER=azure_openai")
        
        llm = AzureChatOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            azure_deployment=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            streaming=True,
            max_retries=3,
            temperature=0.7,
        )
        
        logger.info(
            "llm_initialized",
            provider="azure_openai",
            deployment=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
            streaming=True,
            max_retries=3
        )
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER: {provider}. Must be 'groq' or 'azure_openai'")
    
    return llm
