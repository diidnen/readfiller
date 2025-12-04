import os
from src.utils import load_mbjp
from src.pipeline import run_pipeline
from src.logger import create_logger

DATASET_PATHS = {
    "mbjp": os.path.join("data", "readability_dataset.json"),
}

class MBJPRunner:
    def __init__(self, model_name: str, dataset: str):
        self.dataset = dataset
        self.dataset_path = DATASET_PATHS[dataset]
        self.model_name = model_name
        self.data = []

        # Create logger for this run
        self.logger = create_logger(dataset, model_name)
        self.logger.info(f"Runner initialized (dataset={dataset}, model={model_name})")

    def load(self):
        self.data = load_mbjp(self.dataset_path)
        self.logger.info(f"Loaded {len(self.data)} MBJP tasks")

    def run_one(self, item: dict):
        self.logger.info(f"Running task {item['task_id']}...")

        score = run_pipeline(
            item["code"],
            self.model_name,
            raw_code=True,
            logger=self.logger,
            run_dir=getattr(self.logger, "run_dir", None),
        )

        self.logger.info(f"Task {item['task_id']} score = {score:.4f}")

        return {
            "task_id": item["task_id"],
            "score": score,
        }

    def run_all(self):
        if not self.data:
            self.load()

        results = []
        for item in self.data:
            out = self.run_one(item)
            results.append(out)

        self.logger.info(f"Completed {len(results)} tasks.")
        return results
