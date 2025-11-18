from src.runner import MBJPRunner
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
        print("Single-file mode not implemented here yet.")
    
    elif args.mode == "dataset":
        if args.dataset_name == "mbjp":
            runner = MBJPRunner(args.model, args.dataset_name)
        else:
            raise ValueError("Unknown dataset")

        results = runner.run_all()
        print(results)


if __name__ == "__main__":
    main()
