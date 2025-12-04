from src.runner import MBJPRunner
from src.pipeline import run_pipeline
from src.logger import create_logger
from src.utils import load_mbjp
import argparse
import json
import os

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)

    p_single = sub.add_parser("single")
    p_single.add_argument("task_id", help="Task ID (e.g., MBJP/1) or path to JSON file with task")
    p_single.add_argument("--model", default="gpt4.1nano")
    p_single.add_argument("--dataset", default="mbjp", help="Dataset name (default: mbjp)")
    p_single.add_argument("--fast", action="store_true", help="Use fast mode (fewer test points, faster execution)")

    p_dataset = sub.add_parser("dataset")
    p_dataset.add_argument("dataset_name", choices=["mbjp"])
    p_dataset.add_argument("--model", default="gpt4.1nano")

    args = parser.parse_args()

    if args.mode == "single":
        # Load dataset
        dataset_path = os.path.join("data", "readability_dataset.json")
        data = load_mbjp(dataset_path)
        
        # Find the task
        task = None
        if args.task_id.startswith("MBJP/"):
            # Task ID format
            task = next((item for item in data if item["task_id"] == args.task_id), None)
        elif os.path.exists(args.task_id):
            # JSON file path
            with open(args.task_id, "r", encoding="utf-8") as f:
                task = json.load(f)
        else:
            raise ValueError(f"Task not found: {args.task_id}")
        
        if task is None:
            raise ValueError(f"Task {args.task_id} not found in dataset")
        
        # Run single task
        logger = create_logger("single", args.model)
        logger.info(f"Running single task: {task['task_id']}")
        
        # 默认使用快速模式（除非明确指定 --fast）
        use_fast_mode = not hasattr(args, 'fast') or args.fast
        
        score = run_pipeline(
            task["code"],
            args.model,
            raw_code=True,
            logger=logger,
            fast_mode=use_fast_mode,
        )
        
        result = {
            "task_id": task["task_id"],
            "score": score,
            "readability_score": task.get("readability_score", None),
            "readability_prompt": task.get("readability_prompt", None),
            "model": args.model,
        }
        
        # 保存结果
        results_dir = os.path.join("results")
        os.makedirs(results_dir, exist_ok=True)
        result_file = os.path.join(results_dir, f"{task['task_id'].replace('/', '_')}_result.json")
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2)
        logger.info(f"Result saved to {result_file}")
        
        print("\n" + "="*50)
        print("RESULT:")
        print(json.dumps(result, indent=2))
        print("="*50)
        print(f"\nResult saved to: {result_file}")
        return result
    
    elif args.mode == "dataset":
        if args.dataset_name == "mbjp":
            runner = MBJPRunner(args.model, args.dataset_name)
        else:
            raise ValueError("Unknown dataset")

        results = runner.run_all()
        print(results)


if __name__ == "__main__":
    main()
