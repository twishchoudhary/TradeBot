import logging
import os

def setup_logging(log_filename="trading_bot.log"):
    """
    Sets up the logging configuration for the trading bot.
    Logs DEBUG and above to the log file, and WARNING and above to the console.
    """
    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.DEBUG)
    
    # Avoid duplicate handlers if setup is called multiple times
    if not logger.handlers:
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        )
        
        # File handler (logs everything from DEBUG and above)
        file_handler = logging.FileHandler(log_filename, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # Console handler (only logs WARNING and above to keep the CLI clean)
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
    return logger

# Default logger instance for the package
logger = logging.getLogger("trading_bot")
