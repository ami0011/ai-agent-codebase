import structlog
import logging
from pathlib import Path
from typing import Any, Dict


def setup_logging(log_level: str = "INFO", log_file: str = "logs/agent-service.log"):
    """Setup structlog with file and console outputs"""
    
    # Create logs directory
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        level=getattr(logging, log_level.upper()),
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = None) -> structlog.BoundLogger:
    """Get a configured logger instance"""
    return structlog.get_logger(name)


# Key events to log:
# - api_request_received
# - agent_graph_invoked
# - router_decision
# - agent_response_generated
# - tool_called
# - tool_completed
# - mcp_connection_established
# - mcp_call_started
# - mcp_call_completed
# - error_occurred
# - session_created
# - chat_history_saved

