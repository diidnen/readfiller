# 更新日志

## 2025-11-19 - 修复 Similarity 日志输出

### 问题
之前的版本中，`src/compare.py` 使用 `print()` 输出 similarity 分数，导致：
- ❌ Similarity 分数没有记录到日志文件中
- ❌ 无法追踪每个 k 值对应的相似度
- ❌ 难以分析为什么 similarity 会变化

### 修复
1. **修改 `src/compare.py`**
   - `is_match()` 函数新增 `logger` 参数
   - 使用 `logger.debug()` 而不是 `print()` 输出 similarity
   - 向后兼容：如果没有提供 logger，仍使用 print()

2. **修改 `src/pipeline.py`**
   - 调用 `is_match()` 时传入 logger 参数
   - 确保 similarity 分数记录到日志文件

### 现在的日志格式
```
[2025-11-19 00:20:50] [DEBUG] [k=53/57] Model completion: ...
[2025-11-19 00:20:50] [DEBUG] [Similarity] TED similarity = 0.0675
[2025-11-19 00:21:04] [DEBUG] [k=54/57] Model completion: ...
[2025-11-19 00:21:04] [DEBUG] [Similarity] TED similarity = 0.0306
```

### 如何使用
重新运行任务，现在会包含 similarity 分数：
```bash
python main.py single MBJP/1 --model gpt4.1nano
```

然后可以使用分析脚本：
```bash
python analyze_similarity.py logs/single_gpt4.1nano_YYYYMMDD_HHMMSS.log
python analyze_line_by_line.py logs/single_gpt4.1nano_YYYYMMDD_HHMMSS.log
```

### 测试
运行测试脚本验证修复：
```bash
python test_similarity_logging.py
```

应该看到输出：
```
[Similarity] TED similarity = 1.0000
```

## 其他更新

### 新增文件
- `analyze_similarity.py` - 分析 similarity 变化趋势
- `analyze_line_by_line.py` - 逐行分析代码影响
- `SIMILARITY_EXPLANATION.md` - 解释为什么 similarity 会下降
- `READABILITY_ANALYSIS.md` - 方法的适用性分析
- `EXPERIMENT_DESIGN.md` - 验证实验设计
- `test_similarity_logging.py` - 测试日志输出

### 功能改进
- ✅ Single 模式：可以运行单个任务
- ✅ 自动保存结果到 `results/` 目录
- ✅ 可视化脚本：生成图表
- ✅ Similarity 日志：完整追踪评估过程

