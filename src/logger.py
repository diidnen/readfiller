# logger.py
import logging
import os
from datetime import datetime


def create_logger(dataset: str, model: str, level=logging.DEBUG) -> logging.Logger:
    """
    Create a clean logger with file name = dataset_model_timestamp.log
    """

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, f"{dataset}_{model}_{ts}.log")

    logger = logging.getLogger(f"{dataset}_{model}_{ts}")
    logger.setLevel(level)

    if not logger.handlers:
        formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger
