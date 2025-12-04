"""
从旧的日志文件中提取 model completion，重新计算 similarity 分数
"""
import re
from src.compare import is_match
from src.utils import load_mbjp
import logging

# 设置 logger
logging.basicConfig(level=logging.DEBUG, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

# 读取原始代码
data = load_mbjp("data/readability_dataset.json")
task = next((item for item in data if item["task_id"] == "MBJP/1"), None)
original_code = task["code"].replace("\\n", "\n")  # 转换转义的换行符为实际换行符
lines = [line for line in original_code.splitlines() if line.strip() != ""]

print(f"Original code has {len(lines)} lines\n")
print("="*80)

# 读取日志文件
log_file = "logs/single_gpt4.1nano_20251118_221401.log"
with open(log_file, 'r', encoding='utf-8') as f:
    log_content = f.read()

# 提取所有的 [k=X/57] 和对应的 Model completion
pattern = r'\[k=(\d+)/57\] Model completion: (.*?)(?=\[\d{4}-\d{2}-\d{2}|\Z)'
matches = re.findall(pattern, log_content, re.DOTALL)

print(f"Found {len(matches)} completions in log file\n")
print("="*80)

# 重新计算每个 completion 的 similarity
# 暂时禁用 logger 的输出，只收集数据
from src.compare import tree_edit_similarity, parse_java

results = []
for k_str, completion_text in matches:
    k = int(k_str)
    completion = completion_text.strip()
    
    # 直接计算 similarity，不使用 logger
    try:
        ast_pred = parse_java(completion)
        ast_gold = parse_java("\n".join(lines))
        sim = tree_edit_similarity(ast_pred, ast_gold)
    except Exception as e:
        sim = 0.0
    
    is_matched = sim >= 0.90
    
    # 记录结果
    results.append({
        'k': k,
        'similarity': sim,
        'matched': is_matched
    })
    
    # 只显示进度
    print(f"k={k:2d}/{len(lines)}: similarity={sim:.4f} {'✓' if is_matched else ''}", flush=True)

print("\n" + "="*80)
print("SUMMARY:")
print("="*80)
for r in results:
    status = "✓ MATCHED" if r['matched'] else "✗ No match"
    print(f"k={r['k']:2d}: {status}")

# 找到第一个 match
first_match = next((r for r in results if r['matched']), None)
if first_match:
    score = first_match['k'] / len(lines)
    print(f"\n🎯 First match at k={first_match['k']}, Reconstruction Score = {score:.4f}")
else:
    print(f"\n❌ No match found. Reconstruction Score = 1.0")

