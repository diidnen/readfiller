import json
import re

def load_mbjp(path: str):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data

def load_code(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def extract_code_from_completion(text: str) -> str:
    """
    提取 LLM completion 中的 Java 代码，并自动清理 'java', '```java', '```' 等语言标签。
    """

    # ========== 1) 提取 markdown 代码块 ==========
    if "```" in text:
        parts = text.split("```")
        if len(parts) >= 2:
            code = parts[1].strip()
        else:
            code = text.strip()
    else:
        code = text.strip()

    # ========== 2) 移除开头的语言标签 ==========
    lines = code.splitlines()

    # 如果代码为空，直接返回
    if not lines:
        return code

    first = lines[0].strip()

    # 常见语言标签
    LANG_TAGS = {"java", "```java", "```", "Java"}

    if first in LANG_TAGS:
        lines = lines[1:]  # 删除第一行语言标签

    # ========== 3) 返回清理后的代码 ==========
    return "\n".join(lines).strip()



def remove_comments_and_blank_lines(code: str) -> str:
    """
    去掉所有 Java 注释（单行、多行、文档注释）和空行。
    """
    # 1. 删除多行注释 /* ... */ 或 /** ... */
    code = re.sub(r"/\*[\s\S]*?\*/", "", code)

    # 2. 删除单行注释 //
    code = re.sub(r"//.*", "", code)

    # 3. 按行过滤空行
    lines = code.splitlines()
    cleaned = [line.rstrip() for line in lines if line.strip() != ""]

    return "\n".join(cleaned)
