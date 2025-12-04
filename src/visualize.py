from pathlib import Path
from typing import List, Dict


class HtmlStepWriter:
    """
    Streams a scrolling HTML page showing GT vs LLM per step.
    Safe to view mid-run (HTML remains valid as steps append).
    """

    def __init__(self, run_dir: str) -> None:
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.html_path = self.run_dir / "steps.html"
        self._started = False

    def start(self, title: str, meta: Dict[str, str] | None = None) -> None:
        self.meta = meta or {}
        with self.html_path.open("w", encoding="utf-8") as f:
            f.write(self._header(title))
        self._started = True

    def append_step(
        self,
        step_index: int,
        gt_code: str,
        prompt_len: int,
        completion: str,
        cutoff_chars: int,
    ) -> None:
        if not self._started:
            self.start("ReadFiller Run")

        pred_full = completion
        prompt_span = {"start": 0, "end": prompt_len}
        match_span_gt = {"start": prompt_len, "end": min(prompt_len + cutoff_chars, len(gt_code))}

        gt_html = self._render_code(
            gt_code,
            prompt_spans=[prompt_span],
            match_spans=[match_span_gt] if cutoff_chars > 0 else [],
            mismatch_spans=[{"start": match_span_gt["end"], "end": len(gt_code)}] if cutoff_chars > 0 else [],
        )
        pred_html = self._esc(pred_full)  # no coloring on prediction side

        block = f"""
        <section class="step">
          <div class="step-head">Step {step_index}</div>
          <div class="cols">
            <div class="col">
              <div class="label">Ground Truth</div>
              <pre>{gt_html}</pre>
            </div>
            <div class="col">
              <div class="label">LLM (prompt + prediction)</div>
              <pre>{pred_html}</pre>
            </div>
          </div>
        </section>
        """
        with self.html_path.open("a", encoding="utf-8") as f:
            f.write(block)
            f.flush()

    def finish(self) -> None:
        if not self._started:
            return
        with self.html_path.open("a", encoding="utf-8") as f:
            f.write("</div>\n</body>\n</html>")

    # ---- helpers ----
    def _header(self, title: str) -> str:
        meta_str = " • ".join([f"{k}: {v}" for k, v in self.meta.items()])
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{self._esc(title)}</title>
  <style>
    :root {{
      --bg: #0b1021;
      --panel: #131a33;
      --text: #f5f7ff;
      --muted: #9aa3c1;
      --prompt: #23376b;
      --match: #0f6f4f;
      --mismatch: #8f2d56;
      --border: #1f2947;
      --accent: #4ea1ff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: #0b1021;
      color: var(--text);
      font-family: "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace;
    }}
    header {{
      padding: 14px 18px;
      background: rgba(19,26,51,0.9);
      border-bottom: 1px solid var(--border);
      position: sticky;
      top: 0;
      z-index: 10;
    }}
    h1 {{ margin: 0; font-size: 16px; color: var(--accent); }}
    .meta {{ color: var(--muted); font-size: 12px; margin-top: 4px; }}
    .container {{ padding: 12px; }}
    .step {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 8px;
      margin-bottom: 12px;
      padding: 10px;
    }}
    .step-head {{ font-size: 13px; color: var(--muted); margin-bottom: 8px; }}
    .cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    .col {{ background: rgba(255,255,255,0.02); border: 1px solid var(--border); border-radius: 6px; }}
    .label {{ padding: 6px 10px; font-size: 12px; color: var(--muted); border-bottom: 1px solid var(--border); }}
    pre {{
      margin: 0;
      padding: 10px;
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 13px;
      line-height: 1.35;
      min-height: 60px;
    }}
    .prompt {{ background: var(--prompt); color: #9fc0ff; }}
    .match {{ background: var(--match); color: #b5ffd9; }}
    .mismatch {{ background: var(--mismatch); color: #ffc7dd; }}
  </style>
</head>
<body>
  <header>
    <h1>{self._esc(title)}</h1>
    <div class="meta">{self._esc(meta_str)}</div>
  </header>
  <div class="container">
"""

    def _render_code(
        self,
        text: str,
        prompt_spans: List[Dict[str, int]],
        match_spans: List[Dict[str, int]],
        mismatch_spans: List[Dict[str, int]],
    ) -> str:
        fragments = [{"start": 0, "end": len(text), "cls": ""}]
        for spans, cls in [
            (prompt_spans, "prompt"),
            (match_spans, "match"),
            (mismatch_spans, "mismatch"),
        ]:
            fragments = self._apply_spans(fragments, spans, cls)
        return "".join(
            self._wrap(self._esc(text[f["start"] : f["end"]]), f["cls"])
            for f in fragments
            if f["start"] < f["end"]
        )

    def _apply_spans(self, fragments: List[Dict[str, int]], spans: List[Dict[str, int]], cls: str):
        if not spans:
            return fragments
        spans = sorted(spans, key=lambda s: s["start"])
        new_frags = []
        for frag in fragments:
            frag_start, frag_end = frag["start"], frag["end"]
            for span in spans:
                if span["end"] <= frag_start or span["start"] >= frag_end:
                    continue
                if span["start"] > frag_start:
                    new_frags.append({"start": frag_start, "end": span["start"], "cls": frag["cls"]})
                overlap_start = max(frag_start, span["start"])
                overlap_end = min(frag_end, span["end"])
                new_frags.append({"start": overlap_start, "end": overlap_end, "cls": cls})
                frag_start = overlap_end
            if frag_start < frag_end:
                new_frags.append({"start": frag_start, "end": frag_end, "cls": frag["cls"]})
        # merge adjacent with same class
        merged = []
        for frag in new_frags:
            if merged and merged[-1]["cls"] == frag["cls"] and merged[-1]["end"] == frag["start"]:
                merged[-1]["end"] = frag["end"]
            else:
                merged.append(frag)
        return merged

    def _wrap(self, text: str, cls: str) -> str:
        return f"<span class=\"{cls}\">{text}</span>" if cls else text

    def _esc(self, text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#39;")
        )
