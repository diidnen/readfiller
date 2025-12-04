"""
运行单个任务并可视化结果
"""
import json
import subprocess
import sys
from pathlib import Path

def run_single_task(task_id, model="gpt4.1nano", save_results=True):
    """运行单个任务并返回结果"""
    print(f"Running task {task_id} with model {model}...")
    
    # 运行任务
    result = subprocess.run(
        [sys.executable, "main.py", "single", task_id, "--model", model],
        capture_output=True,
        text=True,
        encoding='utf-8'
    )
    
    if result.returncode != 0:
        print(f"Error running task: {result.stderr}")
        return None
    
    # 从输出中提取结果（查找 JSON 格式的结果）
    output = result.stdout
    print(output)
    
    # 尝试从输出中解析 JSON
    try:
        # 查找 RESULT 部分
        if "RESULT:" in output:
            result_start = output.find("{", output.find("RESULT:"))
            result_end = output.rfind("}") + 1
            if result_start > 0 and result_end > result_start:
                result_json = output[result_start:result_end]
                result_data = json.loads(result_json)
                
                if save_results:
                    # 保存结果
                    results_dir = Path("results")
                    results_dir.mkdir(exist_ok=True)
                    result_file = results_dir / f"{task_id.replace('/', '_')}_result.json"
                    with open(result_file, 'w', encoding='utf-8') as f:
                        json.dump(result_data, f, indent=2)
                    print(f"\nResult saved to {result_file}")
                
                return result_data
    except json.JSONDecodeError as e:
        print(f"Failed to parse result JSON: {e}")
    
    return None

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Run single task and visualize')
    parser.add_argument('task_id', help='Task ID (e.g., MBJP/1)')
    parser.add_argument('--model', default='gpt4.1nano', help='Model name')
    parser.add_argument('--no-viz', action='store_true', help='Skip visualization')
    
    args = parser.parse_args()
    
    # 运行任务
    result = run_single_task(args.task_id, args.model)
    
    if result is None:
        print("Failed to get result")
        return
    
    # 可视化
    if not args.no_viz:
        print("\nGenerating visualization...")
        result_file = Path("results") / f"{args.task_id.replace('/', '_')}_result.json"
        if result_file.exists():
            subprocess.run([sys.executable, "visualize.py", str(result_file), "--single"])
        else:
            # 直接使用结果数据
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(result, f, indent=2)
                temp_file = f.name
            subprocess.run([sys.executable, "visualize.py", temp_file, "--single"])
            Path(temp_file).unlink()

if __name__ == '__main__':
    main()

