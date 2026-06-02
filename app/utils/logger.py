
"""
Logging configuration module for the Career Compass AI application.

This module initializes a centralized logger named 'career_compass' that outputs
system events to both the standard console (stdout) and a rolling log file 
located at 'logs/app.log'. It manages automatic log rotation once files reach 5MB.
"""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / "app.log"


logger = logging.getLogger("career_compass")

logger.setLevel(logging.INFO)

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s"
)


file_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=5 * 1024 * 1024,
    backupCount=5
)

file_handler.setFormatter(formatter)


console_handler = logging.StreamHandler()

console_handler.setFormatter(formatter)


if not logger.handlers:

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


logger.info("Logger initialized successfully")
