# 快速开始指南

## 🚀 运行单个任务并分析 Similarity

### 步骤 1: 运行任务

```powershell
# 设置 API Key（如果还没设置）
$env:OPENAI_API_KEY = [System.Environment]::GetEnvironmentVariable("OPENAI_API_KEY", "User")

# 运行第一个任务
python main.py single MBJP/1 --model gpt4.1nano
```

**预期时间：** 5-15 分钟（取决于代码复杂度）

### 步骤 2: 查看结果

运行完成后，结果会保存在：
- **结果文件：** `results/MBJP_1_result.json`
- **日志文件：** `logs/single_gpt4.1nano_YYYYMMDD_HHMMSS.log`

```powershell
# 查看结果
cat results/MBJP_1_result.json
```

输出示例：
```json
{
  "task_id": "MBJP/1",
  "score": 1.0,
  "readability_score": 3.0,
  "readability_prompt": "low",
  "model": "gpt4.1nano"
}
```

### 步骤 3: 可视化结果

```powershell
# 生成可视化图表
python visualize.py results/MBJP_1_result.json --single --output MBJP_1_visualization.png
```

这会生成一个图表，显示：
- Reconstruction Score（重构分数）
- Readability Score（可读性分数）

### 步骤 4: 分析 Similarity 变化

现在你可以分析每个 k 值的 similarity 变化了！

#### 方法 A: 使用 analyze_similarity.py

```powershell
# 找到最新的日志文件
$logFile = Get-ChildItem logs -Filter "*single*" | Sort-Object LastWriteTime -Descending | Select-Object -First 1

# 分析 similarity 趋势
python analyze_similarity.py $logFile.FullName --output similarity_trend.png --json similarity_data.json
```

**输出：**
- `similarity_trend.png` - 可视化图表
- `similarity_data.json` - 详细数据

#### 方法 B: 使用 analyze_line_by_line.py

```powershell
# 逐行分析代码影响
python analyze_line_by_line.py $logFile.FullName --output line_analysis.png --json line_data.json
```

**输出：**
- `line_analysis.png` - 多维度分析图表
  - Similarity vs k
  - 剩余代码 vs k
  - Similarity 变化率
- `line_data.json` - 每个 k 值的详细分析

### 步骤 5: 查看 Similarity 详细数据

```powershell
# 直接从日志中提取 similarity 分数
Select-String -Path $logFile.FullName -Pattern "Similarity" | ForEach-Object { $_.Line }
```

输出示例：
```
[2025-11-19 00:20:50] [DEBUG] [Similarity] TED similarity = 0.0675
[2025-11-19 00:21:04] [DEBUG] [Similarity] TED similarity = 0.0306
[2025-11-19 00:21:20] [DEBUG] [Similarity] TED similarity = 0.0020
```

## 📊 理解结果

### Reconstruction Score
- **0.0 - 0.5**：代码可读性高（只需少量代码就能理解）
- **0.5 - 0.8**：代码可读性中等
- **0.8 - 1.0**：代码可读性低（需要看到大部分代码）

### Similarity 变化
- **高 → 低**：正常现象（剩余代码减少导致）
- **稳定高**：某些代码段容易预测
- **稳定低**：某些代码段难以预测

## 🔍 深入分析

### 查看完整日志

```powershell
# 查看完整运行过程
Get-Content $logFile.FullName | Select-String -Pattern "k=", "Similarity", "Matched"
```

### 提取关键指标

```powershell
# 提取所有 k 值和 similarity
$content = Get-Content $logFile.FullName -Raw
$matches = [regex]::Matches($content, '\[k=(\d+)/(\d+)\].*?\[Similarity\].*?similarity = ([\d.]+)')

foreach ($match in $matches) {
    $k = $match.Groups[1].Value
    $total = $match.Groups[2].Value
    $sim = $match.Groups[3].Value
    $percent = [math]::Round(([int]$k / [int]$total) * 100, 1)
    Write-Host "k=$k/$total ($percent%) → Similarity=$sim"
}
```

## 📈 批量运行

### 运行多个任务

```powershell
# 运行前 3 个任务
$tasks = @("MBJP/1", "MBJP/10", "MBJP/11")
foreach ($task in $tasks) {
    Write-Host "Running $task..." -ForegroundColor Cyan
    python main.py single $task --model gpt4.1nano
}
```

### 比较结果

```powershell
# 查看所有结果
Get-ChildItem results -Filter "*.json" | ForEach-Object {
    $result = Get-Content $_.FullName | ConvertFrom-Json
    Write-Host "$($result.task_id): Score=$($result.score), Readability=$($result.readability_score)"
}
```

## 🎯 常见任务

### 1. 找到最难预测的代码段

```powershell
# 查找 similarity 最低的位置
$logContent = Get-Content $logFile.FullName
$similarities = $logContent | Select-String -Pattern "Similarity.*= ([\d.]+)"
$minSim = ($similarities.Matches | ForEach-Object { [double]$_.Groups[1].Value } | Measure-Object -Minimum).Minimum
Write-Host "最低 similarity: $minSim"
```

### 2. 分析 similarity 下降趋势

```powershell
# 使用分析脚本
python analyze_similarity.py $logFile.FullName --output analysis.png
```

### 3. 导出数据到 Excel

```powershell
# 导出为 CSV
python analyze_line_by_line.py $logFile.FullName --json data.json

# 转换为 CSV
$data = Get-Content data.json | ConvertFrom-Json
$data | Export-Csv -Path analysis.csv -NoTypeInformation
```

## 🛠️ 故障排除

### 问题 1: 看不到 Similarity 分数

**原因：** 使用的是旧版本代码

**解决：**
```powershell
# 确认修复已应用
Select-String -Path "src\compare.py" -Pattern "logger.debug.*Similarity"
# 应该能找到对应的代码
```

### 问题 2: API Key 错误

**解决：**
```powershell
# 重新设置 API Key
$env:OPENAI_API_KEY = [System.Environment]::GetEnvironmentVariable("OPENAI_API_KEY", "User")
# 或者
$env:OPENAI_API_KEY = "your-api-key-here"
```

### 问题 3: 日志文件太大

**解决：**
```powershell
# 只保留最近 10 个日志
Get-ChildItem logs | Sort-Object LastWriteTime -Descending | Select-Object -Skip 10 | Remove-Item
```

## 📚 参考文档

- **方法论分析：** `READABILITY_ANALYSIS.md`
- **Similarity 解释：** `SIMILARITY_EXPLANATION.md`
- **实验设计：** `EXPERIMENT_DESIGN.md`
- **使用说明：** `USAGE.md`
- **更新日志：** `CHANGELOG.md`

## 💡 提示

1. **第一次运行**：建议先运行一个小任务测试
2. **保存日志**：日志文件很有价值，建议备份
3. **对比分析**：运行多个任务进行对比
4. **可视化**：使用图表更容易发现规律
5. **数据导出**：JSON 格式方便进一步分析

