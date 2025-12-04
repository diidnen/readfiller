from src.runner import MBJPRunner
from src.pipeline import run_pipeline
from src.logger import create_logger
import argparse

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)

    p_single = sub.add_parser("single")
    p_single.add_argument("code_file")
    p_single.add_argument("--model", default="gpt4.1nano")

    p_dataset = sub.add_parser("dataset")
    p_dataset.add_argument("dataset_name", choices=["mbjp"])
    p_dataset.add_argument("--model", default="gpt4.1nano")

    args = parser.parse_args()

    if args.mode == "single":
        logger = create_logger("single", args.model)
        logger.info(f"Single-file run started (file={args.code_file}, model={args.model})")

        score = run_pipeline(
            args.code_file,
            args.model,
            raw_code=False,  # load from file on disk
            logger=logger,
            run_dir=getattr(logger, "run_dir", None),
        )

        logger.info(f"Single-file run completed. score={score:.4f}")
        print({"score": score})
    
    elif args.mode == "dataset":
        if args.dataset_name == "mbjp":
            runner = MBJPRunner(args.model, args.dataset_name)
        else:
            raise ValueError("Unknown dataset")

        results = runner.run_all()
        print(results)


if __name__ == "__main__":
    main()
