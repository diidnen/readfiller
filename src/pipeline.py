from src.utils import load_code, extract_code_from_completion
from src.segment import split_lines, progressive_reveal, expand_to_next_meaningful
from src.llm import get_model
from src.compare import is_match
from src.prompt import Prompts

def run_pipeline(code_file, model_name, raw_code=False, logger=None, fast_mode=True):
    if raw_code:
        code = code_file
    else:
        code = load_code(code_file)

    code = code.replace("\\n", "\n")
    lines = [line for line in code.splitlines() if line.strip() != ""]
    code = "\n".join(lines)
    if logger:
        logger.debug("[CODE SAMPLE]\n" + "\n".join(code.splitlines()[:30]))

    lines = split_lines(code)
    total = len(lines)
    model = get_model(model_name)

    if logger:
        logger.info(f"Pipeline started. Total lines={total}")

    last_k = -1
    for raw_k in progressive_reveal(total, fast_mode=fast_mode):

        k = expand_to_next_meaningful(lines, raw_k)
        if k > total:
            k = total

        if k == last_k:
            continue
        last_k = k

        visible_code = "\n".join(lines[:k])
        prompt = Prompts.build_prompt(visible_code)
        completion_raw = model.complete(prompt)
        completion = extract_code_from_completion(completion_raw)

        if logger:
            logger.debug(f"[k={k}/{total}] Model completion: {completion}")

        # 比较：模型生成的完整代码 vs 原始完整代码
        # 测试：给定前 k 行，模型能否理解并重构出完整代码
        if is_match(completion, lines, threshold=0.90, logger=logger):
            score = k / total
            if logger:
                logger.info(f"Matched at k={k}, score={score:.4f}")
            return score


    if logger:
        logger.info("No match found. Returning 1.0")

    return 1.0
