from pathlib import Path
from typing import Dict
from ..utils.logger import get_logger

logger = get_logger(__name__)

# Cache for loaded prompts
_prompt_cache: Dict[str, str] = {}


def load_prompt(prompt_name: str) -> str:
    """
    Load a prompt from file with caching.
    
    Args:
        prompt_name: Name of the prompt file (without .txt extension)
        
    Returns:
        Prompt content as string
        
    Raises:
        FileNotFoundError: If prompt file doesn't exist
    """
    # Check cache first
    if prompt_name in _prompt_cache:
        logger.debug("prompt_loaded_from_cache", prompt_name=prompt_name)
        return _prompt_cache[prompt_name]
    
    # Get prompt file path
    prompt_dir = Path(__file__).parent.parent / "prompts"
    prompt_file = prompt_dir / f"{prompt_name}.txt"
    
    if not prompt_file.exists():
        error_msg = f"Prompt file not found: {prompt_file}"
        logger.error("prompt_file_not_found", prompt_name=prompt_name, expected_path=str(prompt_file))
        raise FileNotFoundError(error_msg)
    
    # Load prompt
    try:
        with open(prompt_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # Cache it
        _prompt_cache[prompt_name] = content
        
        logger.info("prompt_loaded", prompt_name=prompt_name, length=len(content))
        
        return content
    except Exception as e:
        logger.error("prompt_load_error", prompt_name=prompt_name, error=str(e))
        raise

