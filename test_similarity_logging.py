"""
测试 similarity 分数是否正确输出到日志
"""
from src.compare import is_match
from src.logger import create_logger

# 创建测试 logger
logger = create_logger("test", "gpt4.1nano")

# 测试代码
predicted = """
public class Test {
    public static void main(String[] args) {
        System.out.println("Hello");
    }
}
"""

original_lines = [
    "public class Test {",
    "    public static void main(String[] args) {",
    "        System.out.println(\"Hello\");",
    "    }",
    "}"
]

print("Testing similarity logging...")
result = is_match(predicted, original_lines, threshold=0.90, logger=logger)
print(f"Match result: {result}")
print("\nCheck the log file in logs/ directory for [Similarity] entries")

