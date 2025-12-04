# logger.py
import logging
import os
from datetime import datetime
from pathlib import Path


def create_logger(dataset: str, model: str, level=logging.DEBUG) -> logging.Logger:
    """
    Create a clean logger with file name = dataset_model_timestamp.log
    """

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    base_dir = Path("logs")
    run_dir = base_dir / dataset / model / ts  # extra layer to hold all artifacts
    run_dir.mkdir(parents=True, exist_ok=True)

    log_file = run_dir / "run.log"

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

    # expose run_dir for downstream consumers (e.g., HTML visualization)
    logger.run_dir = str(run_dir)
    logger.run_ts = ts

    return logger
