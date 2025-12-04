# 验证实验设计：LLM 可预测性 vs 代码可读性

## 🎯 研究问题

**主要问题：**
LLM 的代码重构能力（k/total score）是否能有效反映代码的可读性？

**子问题：**
1. LLM score 与人类可读性评分的相关性如何？
2. 哪些代码特征影响 LLM score？
3. LLM score 对哪种类型的可读性最敏感？

## 📊 实验设计

### 实验 1：相关性验证

**目标：** 验证 LLM score 与人类可读性评分的相关性

#### 数据收集
```python
# 1. 代码样本
samples = {
    'high_readability': [
        # 清晰命名、良好结构、适当注释
    ],
    'medium_readability': [
        # 一般代码，有改进空间
    ],
    'low_readability': [
        # 命名混乱、结构复杂、缺少注释
    ]
}

# 2. 人类评分
human_ratings = {
    'sample_id': {
        'overall_readability': 4.5,  # 1-5 分
        'naming_quality': 5.0,
        'structure_clarity': 4.0,
        'comment_quality': 4.0,
    }
}

# 3. LLM 评分
llm_scores = {
    'sample_id': {
        'reconstruction_score': 0.25,  # k/total
        'similarity_at_25%': 0.45,
        'similarity_at_50%': 0.72,
        'similarity_at_75%': 0.88,
    }
}
```

#### 分析方法
```python
# 计算相关性
from scipy.stats import pearsonr, spearmanr

# 主要指标
r_pearson, p_value = pearsonr(
    human_ratings['overall_readability'],
    1 - llm_scores['reconstruction_score']  # 反转：越低越可读
)

# 预期结果
assert r_pearson > 0.5, "中等以上相关性"
assert p_value < 0.05, "统计显著"
```

### 实验 2：边缘案例测试

**目标：** 测试方法在特殊情况下的表现

#### 测试案例

##### Case A: 高重复 vs 循环抽象
```python
# A1: 高重复（容易预测，但可读性差）
def process_data_repetitive():
    result1 = data1 * 2 + 3
    result2 = data2 * 2 + 3
    result3 = data3 * 2 + 3
    # ... 重复 20 次
    return [result1, result2, result3, ...]

# A2: 循环抽象（可能难预测，但可读性好）
def process_data_clean():
    return [data * 2 + 3 for data in dataset]

# 预期
assert llm_score(A1) < llm_score(A2)  # A1 更容易预测
但 human_rating(A1) < human_rating(A2)  # A2 可读性更好
# 结论：重复代码会导致 LLM score 误判
```

##### Case B: 简单命名 vs 描述性命名
```python
# B1: 简单但不清晰
def calc(a, b, c):
    x = a * b
    y = x + c
    return y / 2

# B2: 描述性命名
def calculate_average_price(quantity, unit_price, discount):
    total_before_discount = quantity * unit_price
    total_after_discount = total_before_discount + discount
    return total_after_discount / 2

# 预期
llm_score(B1) ≈ llm_score(B2)  # 结构相同，预测难度类似
但 human_rating(B1) << human_rating(B2)  # B2 明显更可读
# 结论：命名质量的重要性可能被低估
```

##### Case C: 设计模式
```python
# C1: 直接实现（容易预测）
def process_payment(payment_type, amount):
    if payment_type == "credit_card":
        # 信用卡处理逻辑
        validate_card()
        charge_card(amount)
    elif payment_type == "paypal":
        # PayPal 处理逻辑
        validate_paypal()
        charge_paypal(amount)
    # ... 更多条件

# C2: 策略模式（可能难预测）
class PaymentProcessor:
    def __init__(self, strategy: PaymentStrategy):
        self.strategy = strategy
    
    def process(self, amount):
        return self.strategy.execute(amount)

# 预期
llm_score(C1) < llm_score(C2)  # C1 更容易预测
但 human_rating(C1) < human_rating(C2)  # C2 可维护性更好
# 结论：好的抽象可能被误判为"难读"
```

### 实验 3：代码类型影响分析

**目标：** 分析不同代码类型对 LLM score 的影响

#### 代码分类
```python
code_types = {
    'algorithmic': [
        # 排序、搜索、动态规划等算法
        # 特点：逻辑密集，可能难以预测
    ],
    'crud': [
        # 增删改查操作
        # 特点：模式化，容易预测
    ],
    'ui_logic': [
        # 用户界面交互逻辑
        # 特点：事件驱动，中等难度
    ],
    'data_processing': [
        # 数据转换、ETL
        # 特点：管道式，相对容易预测
    ],
    'business_logic': [
        # 业务规则实现
        # 特点：领域依赖，可能难预测
    ]
}
```

#### 分析方法
```python
# 对每种类型计算基线
baselines = {}
for code_type, samples in code_types.items():
    scores = [llm_score(sample) for sample in samples]
    baselines[code_type] = {
        'mean': np.mean(scores),
        'std': np.std(scores),
        'median': np.median(scores)
    }

# 归一化评分
def normalized_score(code, code_type):
    raw_score = llm_score(code)
    baseline = baselines[code_type]['mean']
    return raw_score / baseline

# 结论：不同类型需要不同的评判标准
```

### 实验 4：多阶段预测分析

**目标：** 分析代码不同部分的可预测性

#### 实验设计
```python
# 将代码分为多个阶段
stages = {
    'imports': lines[0:import_end],
    'class_def': lines[import_end:class_body_start],
    'method_signatures': extract_signatures(),
    'method_bodies': extract_bodies(),
    'error_handling': extract_exception_blocks()
}

# 对每个阶段分别评估
stage_scores = {}
for stage_name, stage_code in stages.items():
    stage_scores[stage_name] = evaluate_predictability(stage_code)

# 分析
print("Most predictable:", max(stage_scores, key=stage_scores.get))
print("Least predictable:", min(stage_scores, key=stage_scores.get))

# 预期发现
- imports: 最容易预测
- method_signatures: 相对容易
- method_bodies: 核心逻辑，难度变化大
- error_handling: 可能最难预测，但很重要
```

## 📈 评估指标

### 1. 量化指标

```python
metrics = {
    # 相关性指标
    'pearson_correlation': pearsonr(human, llm),
    'spearman_correlation': spearmanr(human, llm),
    'kendall_tau': kendalltau(human, llm),
    
    # 分类准确性
    'accuracy': accuracy_score(human_labels, llm_labels),
    'precision': precision_score(...),
    'recall': recall_score(...),
    'f1_score': f1_score(...),
    
    # 回归性能
    'mse': mean_squared_error(human, llm),
    'mae': mean_absolute_error(human, llm),
    'r2_score': r2_score(human, llm),
}
```

### 2. 定性分析

```python
# 案例研究
case_studies = {
    'agreement': [
        # LLM 和人类评分一致的案例
    ],
    'disagreement': [
        # LLM 和人类评分不一致的案例
        # 重点分析原因
    ],
    'false_positive': [
        # LLM 认为可读，人类认为不可读
    ],
    'false_negative': [
        # LLM 认为不可读，人类认为可读
    ]
}
```

## 🎯 预期结果与解释

### Hypothesis 1: 中等正相关
```
H1: LLM score 与人类可读性评分呈中等正相关 (r > 0.5)
理由: LLM 能捕捉一些可读性特征，但不是全部
```

### Hypothesis 2: 结构敏感
```
H2: LLM score 对代码结构清晰度最敏感
理由: LLM 主要基于模式匹配和结构理解
```

### Hypothesis 3: 类型差异
```
H3: 不同代码类型的 LLM score 分布显著不同
理由: CRUD 代码比算法代码更容易预测
```

### Hypothesis 4: 局限性
```
H4: LLM score 在以下情况下会失效：
- 高重复代码
- 领域特定逻辑
- 需要外部上下文的代码
```

## 🔬 实施步骤

### Phase 1: 数据准备（1-2 周）
1. 收集 100+ 代码样本（多种类型、多种可读性水平）
2. 招募 5-10 名程序员进行人类评分
3. 运行 LLM 评估获取自动评分

### Phase 2: 基础验证（1 周）
1. 计算相关性指标
2. 初步分析结果
3. 识别问题和异常

### Phase 3: 深入分析（2-3 周）
1. 边缘案例测试
2. 代码类型分析
3. 多阶段预测分析
4. 案例研究

### Phase 4: 改进迭代（2 周）
1. 基于发现改进方法
2. 重新测试
3. 文档化最佳实践

### Phase 5: 论文撰写（3-4 周）
1. 整理实验结果
2. 撰写论文
3. 准备投稿

## 📝 实验脚本模板

```python
# experiment.py
class ReadabilityExperiment:
    def __init__(self):
        self.samples = load_code_samples()
        self.human_ratings = load_human_ratings()
        self.llm_evaluator = LLMEvaluator()
    
    def run_correlation_test(self):
        """实验 1: 相关性测试"""
        llm_scores = [self.llm_evaluator.score(s) for s in self.samples]
        human_scores = [self.human_ratings[s.id] for s in self.samples]
        
        return {
            'pearson': pearsonr(human_scores, llm_scores),
            'spearman': spearmanr(human_scores, llm_scores),
            'visualization': self.plot_correlation(human_scores, llm_scores)
        }
    
    def run_edge_case_test(self):
        """实验 2: 边缘案例测试"""
        edge_cases = self.load_edge_cases()
        results = []
        
        for case in edge_cases:
            llm = self.llm_evaluator.score(case.code)
            human = self.human_ratings[case.id]
            results.append({
                'case': case.name,
                'llm': llm,
                'human': human,
                'delta': abs(llm - human),
                'category': case.category
            })
        
        return self.analyze_edge_cases(results)
    
    def run_type_analysis(self):
        """实验 3: 代码类型分析"""
        by_type = self.group_by_type(self.samples)
        
        results = {}
        for code_type, samples in by_type.items():
            scores = [self.llm_evaluator.score(s) for s in samples]
            results[code_type] = {
                'mean': np.mean(scores),
                'std': np.std(scores),
                'samples': len(samples)
            }
        
        return results
    
    def generate_report(self):
        """生成完整实验报告"""
        report = {
            'correlation_test': self.run_correlation_test(),
            'edge_case_test': self.run_edge_case_test(),
            'type_analysis': self.run_type_analysis(),
            'recommendations': self.generate_recommendations()
        }
        
        self.save_report(report)
        return report

# 运行实验
if __name__ == '__main__':
    experiment = ReadabilityExperiment()
    results = experiment.generate_report()
    print(json.dumps(results, indent=2))
```

## 🎓 论文大纲建议

```
Title: "Measuring Code Readability through LLM Predictability: 
        A Validation Study"

Abstract
1. Introduction
   - 可读性的重要性
   - 现有度量方法的局限
   - LLM 的潜力

2. Related Work
   - 传统可读性度量
   - 程序理解研究
   - LLM 在代码分析中的应用

3. Methodology
   - LLM 可预测性方法描述
   - 实验设计
   - 数据收集

4. Results
   - 相关性分析
   - 边缘案例分析
   - 代码类型影响

5. Discussion
   - 方法的优势
   - 局限性
   - 适用场景

6. Threats to Validity
   - 内部效度
   - 外部效度
   - 构造效度

7. Conclusion & Future Work
```

## ✅ 成功标准

实验被认为成功，如果：
1. ✅ Pearson 相关系数 r > 0.5 且 p < 0.05
2. ✅ 能清楚识别方法的适用场景和局限性
3. ✅ 能提出针对性的改进建议
4. ✅ 结果可重复、可解释

实验为未来工作铺路，即使相关性不高也有价值！
重要的是深入理解为什么，而不仅仅是证明相关性。

