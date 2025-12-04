"""
分析每一行代码对 similarity 的影响
从日志文件中提取信息并分析
"""
import re
import json
from pathlib import Path
from collections import defaultdict

def parse_log_file(log_file):
    """解析日志文件，提取 k 值和 similarity"""
    results = []
    
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取所有 [k=X/Y] 和对应的 similarity
    pattern = r'\[k=(\d+)/(\d+)\].*?\[Similarity\] TED similarity = ([\d.]+)'
    matches = re.findall(pattern, content, re.DOTALL)
    
    for match in matches:
        k, total, similarity = match
        results.append({
            'k': int(k),
            'total': int(total),
            'similarity': float(similarity),
            'percentage': int(k) / int(total) * 100
        })
    
    return sorted(results, key=lambda x: x['k'])

def analyze_similarity_trend(results):
    """分析 similarity 的变化趋势"""
    analysis = {
        'increasing': [],
        'decreasing': [],
        'stable': [],
        'max_similarity': max(results, key=lambda x: x['similarity']),
        'min_similarity': min(results, key=lambda x: x['similarity']),
    }
    
    for i in range(1, len(results)):
        prev = results[i-1]
        curr = results[i]
        
        diff = curr['similarity'] - prev['similarity']
        
        if diff > 0.01:  # 显著增加
            analysis['increasing'].append({
                'from_k': prev['k'],
                'to_k': curr['k'],
                'similarity_change': diff,
                'from_sim': prev['similarity'],
                'to_sim': curr['similarity']
            })
        elif diff < -0.01:  # 显著下降
            analysis['decreasing'].append({
                'from_k': prev['k'],
                'to_k': curr['k'],
                'similarity_change': diff,
                'from_sim': prev['similarity'],
                'to_sim': curr['similarity']
            })
    
    return analysis

def explain_why_similarity_decreases():
    """解释为什么 similarity 会下降"""
    explanation = """
    ## 为什么代码越多，Similarity 越小？
    
    ### 问题根源：
    
    1. **比较对象的问题**：
       - `is_match()` 函数比较的是：**模型生成的完整代码** vs **剩余的隐藏代码 (lines[k:])**
       - 当 k 增加时，`lines[k:]` 变少了（剩余代码越来越少）
       - 但模型生成的 `completion` 是**完整的代码**（包括已看到的部分 + 预测的部分）
    
    2. **为什么 similarity 会下降**：
       - 当 k 很小时（比如 k=4），剩余代码很多（lines[4:] 有 53 行）
       - 模型生成的代码如果结构相似，即使细节不对，也能匹配到很多剩余代码
       - 当 k 很大时（比如 k=57），剩余代码很少（lines[57:] 可能只有几行或空）
       - 模型生成的完整代码与这很少的剩余代码比较，相似度自然很低
    
    3. **具体例子**：
       - k=53: 剩余代码有 4 行，模型生成的代码可能包含这 4 行的结构 → similarity = 0.0675
       - k=54: 剩余代码有 3 行，模型生成的代码与这 3 行比较 → similarity = 0.0306
       - k=57: 剩余代码可能只有 0-1 行，模型生成的完整代码与这极少代码比较 → similarity = 0.0020
    
    ### 正确的理解：
    
    **Similarity 下降并不意味着模型变差了！**
    
    实际上：
    - 当 k 增加时，模型已经看到了更多代码
    - 模型生成的代码应该更接近完整代码
    - 但比较的是"完整代码" vs "剩余代码"，所以 similarity 会下降
    
    ### 这个设计的意图：
    
    这个评估方法想要测试的是：
    - **给定前 k 行代码，模型能否准确预测剩余的代码？**
    - 如果 similarity >= 0.90，说明模型成功预测了剩余代码
    - 如果一直达不到 0.90，说明需要看到更多代码才能准确预测
    
    所以：
    - **Score = k/total** 表示需要看到多少比例的代码才能准确预测
    - Score = 1.0 表示即使看到全部代码，模型也无法准确预测剩余部分（因为剩余部分为空或很少）
    """
    return explanation

def create_visualization(results, output_file='similarity_analysis.png'):
    """创建可视化图表"""
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        
        k_values = [r['k'] for r in results]
        similarities = [r['similarity'] for r in results]
        percentages = [r['percentage'] for r in results]
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        # 上图：Similarity vs k
        ax1.plot(k_values, similarities, 'o-', color='#e74c3c', linewidth=2, markersize=8)
        ax1.set_xlabel('k (Number of visible lines)', fontsize=12, fontweight='bold')
        ax1.set_ylabel('TED Similarity', fontsize=12, fontweight='bold')
        ax1.set_title('Similarity Decreases as More Code is Revealed', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3, linestyle='--')
        ax1.axhline(y=0.90, color='green', linestyle='--', linewidth=2, label='Match Threshold (0.90)')
        ax1.legend()
        
        # 标注关键点
        if results:
            max_idx = max(range(len(results)), key=lambda i: results[i]['similarity'])
            min_idx = min(range(len(results)), key=lambda i: results[i]['similarity'])
            
            ax1.annotate(f'Max: {results[max_idx]["similarity"]:.4f}\n@k={results[max_idx]["k"]}',
                        xy=(results[max_idx]['k'], results[max_idx]['similarity']),
                        xytext=(10, 10), textcoords='offset points',
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
            
            ax1.annotate(f'Min: {results[min_idx]["similarity"]:.4f}\n@k={results[min_idx]["k"]}',
                        xy=(results[min_idx]['k'], results[min_idx]['similarity']),
                        xytext=(10, -30), textcoords='offset points',
                        bbox=dict(boxstyle='round,pad=0.5', facecolor='lightblue', alpha=0.7),
                        arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
        
        # 下图：剩余代码行数 vs k
        remaining_lines = [r['total'] - r['k'] for r in results]
        ax2.plot(k_values, remaining_lines, 's-', color='#3498db', linewidth=2, markersize=8)
        ax2.set_xlabel('k (Number of visible lines)', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Remaining Hidden Lines', fontsize=12, fontweight='bold')
        ax2.set_title('Remaining Code Decreases as k Increases', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3, linestyle='--')
        ax2.invert_yaxis()  # 反转 y 轴，显示剩余代码减少
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Visualization saved to {output_file}")
        return fig
    except ImportError:
        print("matplotlib not available, skipping visualization")
        return None

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Analyze similarity trends from log file')
    parser.add_argument('log_file', help='Path to log file')
    parser.add_argument('--output', '-o', default='similarity_analysis.png', help='Output image file')
    parser.add_argument('--json', '-j', help='Save analysis to JSON file')
    
    args = parser.parse_args()
    
    # 解析日志
    print(f"Parsing log file: {args.log_file}")
    results = parse_log_file(args.log_file)
    
    if not results:
        print("No similarity data found in log file")
        return
    
    print(f"\nFound {len(results)} similarity measurements")
    print("\nSimilarity Trend:")
    print("-" * 60)
    for r in results:
        print(f"k={r['k']:2d}/{r['total']} ({r['percentage']:5.1f}% visible) → Similarity = {r['similarity']:.4f}")
    
    # 分析趋势
    analysis = analyze_similarity_trend(results)
    
    print("\n" + "=" * 60)
    print("ANALYSIS")
    print("=" * 60)
    print(f"Max Similarity: {analysis['max_similarity']['similarity']:.4f} at k={analysis['max_similarity']['k']}")
    print(f"Min Similarity: {analysis['min_similarity']['similarity']:.4f} at k={analysis['min_similarity']['k']}")
    
    if analysis['decreasing']:
        print(f"\nSignificant Decreases ({len(analysis['decreasing'])}):")
        for dec in analysis['decreasing'][:5]:  # 只显示前5个
            print(f"  k={dec['from_k']} → k={dec['to_k']}: {dec['from_sim']:.4f} → {dec['to_sim']:.4f} (Δ={dec['similarity_change']:.4f})")
    
    # 解释
    print("\n" + "=" * 60)
    print(explain_why_similarity_decreases())
    
    # 保存 JSON
    if args.json:
        output_data = {
            'results': results,
            'analysis': {
                'max_similarity': analysis['max_similarity'],
                'min_similarity': analysis['min_similarity'],
                'decreasing_trends': analysis['decreasing'][:10]
            }
        }
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2)
        print(f"\nAnalysis saved to {args.json}")
    
    # 可视化
    create_visualization(results, args.output)

if __name__ == '__main__':
    main()

