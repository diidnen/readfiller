def split_lines(code):
    return code.splitlines()

def progressive_reveal(total, step=1):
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

