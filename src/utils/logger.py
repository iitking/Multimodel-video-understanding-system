"""Structured logger using Rich and standard logging."""
import logging
from rich.logging import RichHandler
from rich.console import Console

console = Console()

def setup_logger(name: str = "mvu", level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = RichHandler(
            console=console,
            rich_tracebacks=True,
            tracebacks_show_locals=False,
            markup=True
        )
        handler.setFormatter(logging.Formatter("%(message)s", datefmt="[%X]"))
        logger.addHandler(handler)
        logger.setLevel(level)
    return logger

logger = setup_logger()
