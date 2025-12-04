def split_lines(code):
    return code.splitlines()

def progressive_reveal(total, step=1, fast_mode=False):
    """
    渐进式揭示代码行数
    
    Args:
        total: 总行数
        step: 步长（在非快速模式下使用）
        fast_mode: 是否使用快速模式（跳跃式测试关键点）
    """
    if fast_mode:
        # 快速模式：只测试关键百分比点
        # 这可以大幅减少 API 调用次数，提升速度
        percentages = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]
        for p in percentages:
            k = max(1, int(total * p))
            yield k
    else:
        # 标准模式：按步长测试每个点
        for k in range(1, total + 1, step):
            yield k

def is_meaningful_line(line: str) -> bool:
    stripped = line.strip()

    # Skip structural lines
    if stripped in ["{", "}"]:
        return False
    
    # Skip imports & package
    if stripped.startswith("import "):
        return False
    if stripped.startswith("package "):
        return False

    return True


def expand_to_next_meaningful(lines, k):
    total = len(lines)
    if k >= total:
        return k

    # If line k is meaningful, return k
    if is_meaningful_line(lines[k]):
        return k

    # Otherwise, skip forward
    while k < total and not is_meaningful_line(lines[k]):
        k += 1

    return k

