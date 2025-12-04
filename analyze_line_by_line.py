"""
分析每一行代码对 similarity 的影响
通过提取模型预测的剩余部分，只比较剩余部分 vs 真实剩余部分
"""
import re
import json
from pathlib import Path

def extract_completion_from_log(log_file):
    """从日志中提取每个 k 值对应的模型生成代码"""
    results = []
    
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 匹配模式：[k=X/Y] Model completion: ... [Similarity] TED similarity = Z
    pattern = r'\[k=(\d+)/(\d+)\].*?Model completion: (.*?)(?=\[Similarity\]|\[k=|\Z)'
    matches = re.findall(pattern, content, re.DOTALL)
    
    similarity_pattern = r'\[Similarity\] TED similarity = ([\d.]+)'
    similarities = re.findall(similarity_pattern, content)
    
    for i, (k, total, completion) in enumerate(matches):
        similarity = float(similarities[i]) if i < len(similarities) else None
        results.append({
            'k': int(k),
            'total': int(total),
            'completion': completion.strip(),
            'similarity': similarity
        })
    
    return sorted(results, key=lambda x: x['k'])

def extract_remaining_part(completion, visible_lines):
    """尝试从完整代码中提取预测的剩余部分"""
    # 这是一个启发式方法：假设模型生成的代码包含可见部分和预测部分
    # 我们需要找到预测部分（通常是可见部分之后的内容）
    
    # 简单方法：如果 completion 以 visible_lines 开头，提取后面的部分
    visible_code = "\n".join(visible_lines)
    
    if completion.startswith(visible_code):
        remaining = completion[len(visible_code):].strip()
        # 移除可能的代码块标记
        remaining = re.sub(r'^```\w*\n?', '', remaining)
        remaining = re.sub(r'\n?```$', '', remaining)
        return remaining.strip()
    
    # 如果 completion 不包含可见部分，可能模型只生成了预测部分
    return completion

def analyze_why_similarity_decreases(results, original_code_lines):
    """分析为什么 similarity 会下降"""
    analysis = []
    
    for i, result in enumerate(results):
        k = result['k']
        visible_lines = original_code_lines[:k]
        remaining_lines = original_code_lines[k:]
        
        # 提取模型预测的剩余部分
        predicted_remaining = extract_remaining_part(result['completion'], visible_lines)
        
        # 分析
        analysis_item = {
            'k': k,
            'visible_lines_count': len(visible_lines),
            'remaining_lines_count': len(remaining_lines),
            'predicted_remaining_lines': len(predicted_remaining.split('\n')) if predicted_remaining else 0,
            'similarity': result['similarity'],
            'visible_percentage': k / result['total'] * 100,
            'remaining_percentage': len(remaining_lines) / result['total'] * 100,
        }
        
        # 计算相似度变化
        if i > 0:
            prev_sim = results[i-1]['similarity']
            curr_sim = result['similarity']
            analysis_item['similarity_change'] = curr_sim - prev_sim
            analysis_item['similarity_trend'] = 'increasing' if curr_sim > prev_sim else 'decreasing'
        else:
            analysis_item['similarity_change'] = 0
            analysis_item['similarity_trend'] = 'initial'
        
        analysis.append(analysis_item)
    
    return analysis

def create_detailed_visualization(analysis, output_file='line_by_line_analysis.png'):
    """创建详细的可视化"""
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        
        fig, axes = plt.subplots(3, 1, figsize=(14, 12))
        
        k_values = [a['k'] for a in analysis]
        similarities = [a['similarity'] for a in analysis if a['similarity'] is not None]
        remaining_counts = [a['remaining_lines_count'] for a in analysis]
        visible_counts = [a['visible_lines_count'] for a in analysis]
        
        # 上图：Similarity vs k
        ax1 = axes[0]
        ax1.plot(k_values[:len(similarities)], similarities, 'o-', color='#e74c3c', linewidth=2, markersize=6)
        ax1.set_xlabel('k (Number of visible lines)', fontsize=11, fontweight='bold')
        ax1.set_ylabel('TED Similarity', fontsize=11, fontweight='bold')
        ax1.set_title('Why Similarity Decreases: Complete Code vs Remaining Code', fontsize=13, fontweight='bold')
        ax1.grid(True, alpha=0.3, linestyle='--')
        ax1.axhline(y=0.90, color='green', linestyle='--', linewidth=2, label='Match Threshold (0.90)')
        ax1.legend()
        
        # 中图：剩余代码行数 vs k
        ax2 = axes[1]
        ax2.plot(k_values, remaining_counts, 's-', color='#3498db', linewidth=2, markersize=6, label='Remaining Lines')
        ax2.plot(k_values, visible_counts, '^-', color='#2ecc71', linewidth=2, markersize=6, label='Visible Lines')
        ax2.set_xlabel('k (Number of visible lines)', fontsize=11, fontweight='bold')
        ax2.set_ylabel('Number of Lines', fontsize=11, fontweight='bold')
        ax2.set_title('Code Distribution: Visible vs Remaining', fontsize=13, fontweight='bold')
        ax2.grid(True, alpha=0.3, linestyle='--')
        ax2.legend()
        
        # 下图：相似度变化率
        ax3 = axes[2]
        if len(analysis) > 1:
            changes = [a.get('similarity_change', 0) for a in analysis[1:]]
            k_changes = k_values[1:]
            colors = ['red' if c < 0 else 'green' for c in changes]
            ax3.bar(k_changes, changes, color=colors, alpha=0.6, edgecolor='black')
            ax3.axhline(y=0, color='black', linestyle='-', linewidth=1)
            ax3.set_xlabel('k (Number of visible lines)', fontsize=11, fontweight='bold')
            ax3.set_ylabel('Similarity Change (Δ)', fontsize=11, fontweight='bold')
            ax3.set_title('Similarity Change Rate', fontsize=13, fontweight='bold')
            ax3.grid(True, alpha=0.3, linestyle='--', axis='y')
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Visualization saved to {output_file}")
        return fig
    except ImportError:
        print("matplotlib not available, skipping visualization")
        return None

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Analyze line-by-line impact on similarity')
    parser.add_argument('log_file', help='Path to log file')
    parser.add_argument('--code-file', help='Path to original code file (JSON)')
    parser.add_argument('--output', '-o', default='line_by_line_analysis.png', help='Output image file')
    parser.add_argument('--json', '-j', help='Save analysis to JSON file')
    
    args = parser.parse_args()
    
    # 加载原始代码
    if args.code_file:
        with open(args.code_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                task = data[0]  # 取第一个任务
            else:
                task = data
            original_code = task['code'].replace('\\n', '\n')
    else:
        # 从数据集加载
        dataset_path = Path('data/readability_dataset.json')
        with open(dataset_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            task = data[0]  # MBJP/1
            original_code = task['code'].replace('\\n', '\n')
    
    original_code_lines = [line for line in original_code.splitlines() if line.strip()]
    
    # 解析日志
    print(f"Parsing log file: {args.log_file}")
    results = extract_completion_from_log(args.log_file)
    
    if not results:
        print("No completion data found in log file")
        return
    
    print(f"\nFound {len(results)} completion records")
    
    # 分析
    analysis = analyze_why_similarity_decreases(results, original_code_lines)
    
    # 打印分析结果
    print("\n" + "=" * 80)
    print("LINE-BY-LINE ANALYSIS")
    print("=" * 80)
    print(f"{'k':<5} {'Visible%':<10} {'Remaining':<10} {'Similarity':<12} {'Change':<10} {'Trend':<10}")
    print("-" * 80)
    
    for a in analysis[:10]:  # 只显示前10个
        change_str = f"{a['similarity_change']:+.4f}" if a.get('similarity_change') else "N/A"
        sim_str = f"{a['similarity']:.4f}" if a['similarity'] else "N/A"
        print(f"{a['k']:<5} {a['visible_percentage']:>6.1f}%   {a['remaining_lines_count']:<10} {sim_str:<12} {change_str:<10} {a['similarity_trend']:<10}")
    
    # 解释
    print("\n" + "=" * 80)
    print("EXPLANATION")
    print("=" * 80)
    print("""
    Why Similarity Decreases:
    
    1. Comparison Logic:
       - Comparing: Model's FULL completion vs REMAINING code (lines[k:])
       - When k increases → remaining code decreases
       - Full code (50+ lines) vs Few lines (4 lines) → Low similarity
    
    2. Tree Edit Distance:
       - TED compares AST structures
       - When remaining AST is small, even small differences cause low similarity
       - Normalization: sim = 1 - dist / max_size
       - Small max_size → Low similarity even with small dist
    
    3. This is EXPECTED behavior:
       - Score = 1.0 means: "Need to see ALL code to understand"
       - This indicates LOW code readability
       - The code is hard to predict from partial context
    """)
    
    # 保存 JSON
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2)
        print(f"\nAnalysis saved to {args.json}")
    
    # 可视化
    create_detailed_visualization(analysis, args.output)

if __name__ == '__main__':
    main()

