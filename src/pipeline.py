from bisect import bisect_right
from dataclasses import dataclass
from typing import Optional

from src.utils import (
    load_code,
    extract_code_from_completion,
    remove_comments_and_blank_lines,
)
from src.segment import progressive_reveal
from src.llm import get_model, BaseLLM
from src.compare import JavaParser, StructuralComparer, StructuralNormalizer
from src.prompt import Prompts
from src.visualize import HtmlStepWriter


@dataclass
class PipelineResult:
    read_chars: int
    total_chars: int
    score: float
    last_compare: Optional[int]
    html_path: Optional[str]


class ReadingPipeline:
    """Iteratively predicts code, skips matched regions, and tracks reading cost."""

    def __init__(self, model_name: str, threshold: float = 0.9, logger=None):
        self.model: BaseLLM = get_model(model_name)
        self.threshold = threshold
        self.logger = logger
        parser = JavaParser()
        normalizer = StructuralNormalizer()
        self.comparer = StructuralComparer(parser, normalizer)

    def run(self, code_file: str, raw_code: bool = False, run_dir: Optional[str] = None) -> PipelineResult:
        code = code_file if raw_code else load_code(code_file)
        code = code.replace("\\n", "\n")

        # Remove comments/blank lines so AST positions align with what we expose.
        code_clean = remove_comments_and_blank_lines(code)

        if self.logger:
            self.logger.debug("[CODE SAMPLE]\n" + "\n".join(code_clean.splitlines()[:30]))

        total_chars = len(code_clean)

        if self.logger:
            self.logger.info(f"Pipeline started. Total chars={total_chars}")

        root = self.comparer.parser.parse(code_clean)
        nodes = self.comparer.normalizer.to_sequence(root, code_clean)
        boundaries = self.comparer.normalizer.boundary_offsets(nodes, total_chars)

        cursor_offset = 0  # byte offset we want the model to start predicting from.
        read_upto_offset = 0  # highest byte offset we've counted as "read".
        read_chars = 0
        last_compare: Optional[int] = None
        step_idx = 1

        html_writer: Optional[HtmlStepWriter] = None
        if run_dir:
            meta = {"model": self.model.__class__.__name__, "file": code_file}
            html_writer = HtmlStepWriter(run_dir)
            html_writer.start("ReadFiller Run", meta=meta)

        while cursor_offset < total_chars:
            progressed = False
            start_idx = bisect_right(boundaries, cursor_offset)
            remaining = len(boundaries) - start_idx
            if remaining <= 0:
                break

            for raw_k in progressive_reveal(remaining):
                target_idx = start_idx + raw_k - 1
                target_offset = boundaries[target_idx]
                if target_offset <= cursor_offset:
                    continue

                # Count only newly read characters beyond both the cursor and prior reads.
                start_count = max(read_upto_offset, cursor_offset)
                additional_read_chars = max(0, target_offset - start_count)
                if additional_read_chars > 0:
                    read_chars += additional_read_chars
                    read_upto_offset = target_offset

                visible_code = code_clean[:target_offset]
                prompt = Prompts.build_prompt(visible_code)

                completion_raw = self.model.complete(prompt)
                completion = extract_code_from_completion(completion_raw)
                completion_clean = remove_comments_and_blank_lines(completion)
                prompt_clean_len = target_offset
                trimmed_pred_clean = (
                    completion_clean[prompt_clean_len:]
                    if completion_clean.startswith(code_clean[:prompt_clean_len])
                    else completion_clean
                )

                # ⭐ 新增：记录 GT 全部代码 + LLM 输出全部代码 ⭐
                if self.logger:
                    self.logger.debug(
                        "\n========== GT FULL CODE ==========\n"
                        + code  # 注意：这是整个文件的原始内容
                        + "\n========== LLM FULL PREDICTION ==========\n"
                        + completion  # 这是完整的 LLM 预测
                        + "\n==========================================\n"
                    )

                remainder_code = code_clean[target_offset:]
                matched_nodes = self.comparer.compare_clean(remainder_code, trimmed_pred_clean)
                last_compare = matched_nodes
                cutoff_chars = self.comparer.matched_cutoff(remainder_code, matched_nodes)

                if html_writer:
                    html_writer.append_step(
                        step_index=step_idx,
                        gt_code=code_clean,
                        prompt_len=len(visible_code),
                        completion=completion,
                        cutoff_chars=cutoff_chars,
                    )
                    step_idx += 1

                if self.logger:
                    self.logger.debug(
                        f"[cursor_offset={cursor_offset}, target_offset={target_offset}, remaining_boundaries={remaining}] "
                        f"matched_nodes={matched_nodes}, cutoff_chars={cutoff_chars}, read_chars={read_chars}"
                    )

                if matched_nodes > 0 and cutoff_chars > 0:
                    cursor_offset = target_offset + cutoff_chars
                    progressed = True
                    break

            if not progressed:
                # Fallback: consume one character to avoid getting stuck.
                if cursor_offset >= total_chars:
                    break
                next_offset = min(cursor_offset + 1, total_chars)
                additional_read_chars = max(0, next_offset - max(read_upto_offset, cursor_offset))
                read_chars += additional_read_chars
                read_upto_offset = max(read_upto_offset, next_offset)
                cursor_offset = next_offset

        score = read_chars / total_chars if total_chars else 1.0
        if self.logger:
            self.logger.info(f"Pipeline completed. read_chars={read_chars}, total_chars={total_chars}, score={score:.4f}")

        if html_writer:
            html_writer.finish()

        return PipelineResult(
            read_chars=read_chars,
            total_chars=total_chars,
            score=score,
            last_compare=last_compare,
            html_path=str(html_writer.html_path) if html_writer else None,
        )


def run_pipeline(code_file, model_name, raw_code=False, logger=None, run_dir: Optional[str] = None):
    pipeline = ReadingPipeline(model_name=model_name, logger=logger)
    result = pipeline.run(code_file=code_file, raw_code=raw_code, run_dir=run_dir)
    return result.score
