# ReadFiller 使用指南

## 已完成的功能

### 1. Single 模式 - 运行单个任务

现在可以运行单个任务了！使用以下命令：

```bash
python main.py single MBJP/1 --model gpt4.1nano
```

**参数说明：**
- `MBJP/1`: 任务ID（从 `data/readability_dataset.json` 中查找）
- `--model`: 使用的模型（默认: gpt4.1nano）

**输出：**
- 结果会保存到 `results/MBJP_1_result.json`
- 控制台会显示详细的运行日志和最终结果

### 2. 可视化结果

运行任务后，可以使用可视化脚本查看结果：

```bash
# 可视化单个任务的结果
python visualize.py results/MBJP_1_result.json --single

# 或者可视化多个任务的结果（如果有多个结果文件）
python visualize.py results/ --output results_combined.png
```

### 3. 运行并可视化（一步完成）

也可以使用便捷脚本：

```bash
python run_and_visualize.py MBJP/1 --model gpt4.1nano
```

## 结果说明

### Reconstruction Score（重构分数）
- **分数 < 0.5**: 模型只需要很少的代码就能重构出完整代码（代码可读性高）
- **分数 0.5-0.8**: 中等难度，需要一定量的代码才能重构
- **分数 > 0.8**: 模型需要看到大部分代码才能重构（代码可读性低）

### 结果文件格式

```json
{
  "task_id": "MBJP/1",
  "score": 0.1234,
  "readability_score": 3.0,
  "readability_prompt": "low",
  "model": "gpt4.1nano"
}
```

## 运行第一个任务示例

```bash
# 1. 运行任务（这可能需要几分钟，因为需要调用 OpenAI API）
python main.py single MBJP/1 --model gpt4.1nano

# 2. 可视化结果
python visualize.py results/MBJP_1_result.json --single --output MBJP_1_result.png
```

## 注意事项

1. **API 调用**: 每个任务可能需要多次调用 OpenAI API，请确保：
   - `OPENAI_API_KEY` 环境变量已设置
   - 有足够的 API 额度

2. **运行时间**: 单个任务可能需要 5-15 分钟，取决于代码复杂度和模型响应时间

3. **日志文件**: 所有运行日志保存在 `logs/` 目录下，可以查看详细过程

4. **结果保存**: 结果自动保存到 `results/` 目录，文件名为 `{TASK_ID}_result.json`

## 下一步

运行完第一个任务后，你可以：
1. 查看生成的可视化图表
2. 分析结果，了解代码的可读性
3. 运行更多任务进行对比
4. 运行整个数据集：`python main.py dataset mbjp --model gpt4.1nano`

