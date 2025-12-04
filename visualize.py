"""
可视化 ReadFiller 评估结果
"""
import json
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import argparse

def load_results(results_file):
    """加载结果文件"""
    with open(results_file, 'r', encoding='utf-8') as f:
        if results_file.endswith('.json'):
            return json.load(f)
        else:
            # 假设是日志文件，尝试解析
            return None

def visualize_single_result(result):
    """可视化单个任务的结果"""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # 左图：分数展示
    ax1 = axes[0]
    task_id = result.get('task_id', 'Unknown')
    score = result.get('score', 0)
    readability_score = result.get('readability_score', None)
    
    # 创建柱状图
    labels = ['Reconstruction\nScore']
    values = [score]
    colors = ['#2ecc71' if score < 0.5 else '#e74c3c' if score > 0.8 else '#f39c12']
    
    if readability_score is not None:
        labels.append('Readability\nScore')
        values.append(readability_score / 5.0)  # 归一化到 0-1
        colors.append('#3498db')
    
    bars = ax1.bar(labels, values, color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)
    ax1.set_ylim(0, 1.1)
    ax1.set_ylabel('Score (Normalized)', fontsize=12, fontweight='bold')
    ax1.set_title(f'Task: {task_id}', fontsize=14, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    
    # 在柱状图上添加数值标签
    for bar, val in zip(bars, values):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                f'{val:.3f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # 右图：解释性文本
    ax2 = axes[1]
    ax2.axis('off')
    
    info_text = f"""
    Task ID: {task_id}
    
    Reconstruction Score: {score:.4f}
    {'Readability Score: ' + str(readability_score) if readability_score else ''}
    {'Readability Prompt: ' + result.get('readability_prompt', 'N/A') if result.get('readability_prompt') else ''}
    
    Interpretation:
    • Score < 0.5: Model needs less code to reconstruct
    • Score 0.5-0.8: Moderate reconstruction difficulty
    • Score > 0.8: Model needs most of the code
    """
    
    ax2.text(0.1, 0.5, info_text, fontsize=11, verticalalignment='center',
            family='monospace', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    return fig

def visualize_multiple_results(results):
    """可视化多个任务的结果"""
    if isinstance(results, dict):
        results = [results]
    
    n = len(results)
    if n == 0:
        print("No results to visualize")
        return
    
    fig, axes = plt.subplots(2, 1, figsize=(14, 10))
    
    # 上图：所有任务的分数对比
    ax1 = axes[0]
    task_ids = [r.get('task_id', f'Task {i}') for i, r in enumerate(results)]
    scores = [r.get('score', 0) for r in results]
    readability_scores = [r.get('readability_score', None) for r in results]
    
    x = np.arange(len(task_ids))
    width = 0.35
    
    bars1 = ax1.bar(x - width/2, scores, width, label='Reconstruction Score', 
                   color='#3498db', alpha=0.8, edgecolor='black')
    
    # 如果有可读性分数，也显示
    if any(rs is not None for rs in readability_scores):
        normalized_readability = [rs/5.0 if rs is not None else 0 for rs in readability_scores]
        bars2 = ax1.bar(x + width/2, normalized_readability, width, 
                       label='Readability Score (normalized)', 
                       color='#e74c3c', alpha=0.8, edgecolor='black')
    
    ax1.set_xlabel('Task ID', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Score', fontsize=12, fontweight='bold')
    ax1.set_title('Reconstruction Scores Across Tasks', fontsize=14, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(task_ids, rotation=45, ha='right')
    ax1.legend()
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.set_ylim(0, 1.1)
    
    # 添加数值标签
    for bar in bars1:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                f'{height:.2f}', ha='center', va='bottom', fontsize=9)
    
    # 下图：分数分布直方图
    ax2 = axes[1]
    ax2.hist(scores, bins=20, color='#2ecc71', alpha=0.7, edgecolor='black')
    ax2.set_xlabel('Reconstruction Score', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Frequency', fontsize=12, fontweight='bold')
    ax2.set_title('Score Distribution', fontsize=14, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    
    # 添加统计信息
    mean_score = np.mean(scores)
    median_score = np.median(scores)
    ax2.axvline(mean_score, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_score:.3f}')
    ax2.axvline(median_score, color='blue', linestyle='--', linewidth=2, label=f'Median: {median_score:.3f}')
    ax2.legend()
    
    plt.tight_layout()
    return fig

def main():
    parser = argparse.ArgumentParser(description='Visualize ReadFiller results')
    parser.add_argument('results', help='Results JSON file or single result dict')
    parser.add_argument('--output', '-o', help='Output image file (default: results.png)')
    parser.add_argument('--single', action='store_true', help='Visualize as single result')
    
    args = parser.parse_args()
    
    # 加载结果
    if args.results.endswith('.json'):
        with open(args.results, 'r', encoding='utf-8') as f:
            results = json.load(f)
    else:
        # 尝试解析为 JSON 字符串
        results = json.loads(args.results)
    
    # 确定是单个结果还是多个结果
    if isinstance(results, dict):
        results = [results]
        single_mode = True
    elif isinstance(results, list) and len(results) == 1:
        single_mode = True
    else:
        single_mode = args.single
    
    # 可视化
    if single_mode or len(results) == 1:
        fig = visualize_single_result(results[0])
    else:
        fig = visualize_multiple_results(results)
    
    # 保存
    output_file = args.output or 'results.png'
    fig.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"Visualization saved to {output_file}")
    
    # 显示
    plt.show()

if __name__ == '__main__':
    main()

