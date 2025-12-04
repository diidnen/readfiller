from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import subprocess
import sys
import platform

from tree_sitter import Language, Parser, Node as TsNode

from src.utils import remove_comments_and_blank_lines

ROOT_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT_DIR / "build"
GRAMMAR_DIR = ROOT_DIR / "tree-sitter-java"

# Determine the correct library extension based on platform
if platform.system() == "Windows":
    LANG_SO_PATH = BUILD_DIR / "java.dll"
elif platform.system() == "Darwin":
    LANG_SO_PATH = BUILD_DIR / "java.dylib"
else:
    LANG_SO_PATH = BUILD_DIR / "java.so"


def load_java_language() -> Language:
    """Load Java language for tree-sitter, using tree-sitter-java package if available."""
    # First, try to use the tree-sitter-java package (preferred method)
    try:
        from tree_sitter_java import language as java_language_fn
        return Language(java_language_fn())
    except ImportError:
        pass
    
    # Fallback: try to build from source if library doesn't exist
    BUILD_DIR.mkdir(exist_ok=True)
    if not LANG_SO_PATH.exists():
        # Try to use build_library if available (tree-sitter < 0.21)
        if hasattr(Language, 'build_library'):
            Language.build_library(str(LANG_SO_PATH), [str(GRAMMAR_DIR)])
        else:
            # For newer versions, try to use tree-sitter CLI
            # This is a fallback - you may need to install tree-sitter CLI separately
            raise RuntimeError(
                f"Language library not found at {LANG_SO_PATH}. "
                "Please install tree-sitter-java package: pip install tree-sitter-java"
            )
    return Language(str(LANG_SO_PATH), "java")


SKIP_TYPES = {
    "identifier",
    "type_identifier",
    "scoped_identifier",
    # Large structural wrappers we don't want to match/skip wholesale
    "program",
    "class_declaration",
    "interface_declaration",
    "enum_declaration",
    "record_declaration",
    "annotation_type_declaration",
    "method_declaration",
    "constructor_declaration",
    "block",
    "decimal_integer_literal",
    "hex_integer_literal",
    "octal_integer_literal",
    "binary_integer_literal",
    "decimal_floating_point_literal",
    "hex_floating_point_literal",
    "string_literal",
    "character_literal",
    "true",
    "false",
    "null_literal",
    "ERROR",
}


@dataclass
class NodeInfo:
    """Lightweight structural node with source span for cutoff reporting."""

    signature: str
    start_byte: int
    end_byte: int
    start_line: int
    end_line: int


class JavaParser:
    """Wraps tree-sitter Java parser and builds the .so on demand."""

    def __init__(self) -> None:
        self.language = load_java_language()
        self.parser = Parser(self.language)

    def parse(self, code: str) -> TsNode:
        return self.parser.parse(code.encode("utf-8")).root_node


class StructuralNormalizer:
    """Converts a Java AST into a simplified, identifier-agnostic sequence."""

    def __init__(self, skip_types: Optional[set[str]] = None, min_span_bytes: int = 12) -> None:
        self.skip_types = skip_types or SKIP_TYPES
        # Very small nodes (e.g., tiny expressions) are ignored to avoid over-fragmenting.
        self.min_span_bytes = max(1, min_span_bytes)

    def to_sequence(self, root: TsNode, source_code: str) -> List[NodeInfo]:
        sequence: List[NodeInfo] = []
        stack = [root]

        while stack:
            node = stack.pop()
            if not node.is_named or node.is_missing:
                continue

            signature = self._signature(node)
            span = node.end_byte - node.start_byte
            if signature and span >= self.min_span_bytes:
                start_line = node.start_point[0] + 1  # convert to 1-based
                end_line = node.end_point[0] + 1
                sequence.append(
                    NodeInfo(
                        signature=signature,
                        start_byte=node.start_byte,
                        end_byte=node.end_byte,
                        start_line=start_line,
                        end_line=end_line,
                    )
                )

            # Pre-order: push children in reverse so left-most is processed next.
            for child in reversed(node.children):
                stack.append(child)

        # Ensure deterministic source order for downstream prefix slicing.
        sequence.sort(key=lambda n: n.start_byte)
        return sequence

    def boundary_offsets(self, nodes: List[NodeInfo], total_length: int) -> List[int]:
        """Return sorted unique end offsets that can be used as reveal breakpoints."""
        offsets = sorted({n.end_byte for n in nodes if n.end_byte > 0})
        if total_length > 0 and (not offsets or offsets[-1] != total_length):
            offsets.append(total_length)
        return offsets

    def _signature(self, node: TsNode) -> Optional[str]:
        if node.type in self.skip_types:
            return None
        return node.type


class StructuralComparer:
    """Computes prefix similarity and cutoff offset between gold and predicted code."""

    def __init__(self, parser: JavaParser, normalizer: StructuralNormalizer) -> None:
        self.parser = parser
        self.normalizer = normalizer

    def compare(self, gold_code: str, pred_code: str) -> int:
        gold_clean = remove_comments_and_blank_lines(gold_code)
        pred_clean = remove_comments_and_blank_lines(pred_code)
        return self.compare_clean(gold_clean, pred_clean)

    def compare_clean(self, gold_clean: str, pred_clean: str) -> int:
        gold_root = self.parser.parse(gold_clean)
        pred_root = self.parser.parse(pred_clean)

        gold_nodes = self.normalizer.to_sequence(gold_root, gold_clean)
        pred_nodes = self.normalizer.to_sequence(pred_root, pred_clean)

        matched = 0

        for gold_node, pred_node in zip(gold_nodes, pred_nodes):
            if gold_node.signature == pred_node.signature:
                matched += 1
            else:
                break

        return matched

    def matched_cutoff(self, code: str, matched_nodes: int) -> int:
        """Return byte offset (in cleaned code) through the end of matched_nodes."""
        if matched_nodes <= 0:
            return 0
        code_clean = remove_comments_and_blank_lines(code)
        root = self.parser.parse(code_clean)
        nodes = self.normalizer.to_sequence(root, code_clean)
        if len(nodes) < matched_nodes:
            return len(code_clean)
        cutoff = nodes[matched_nodes - 1].end_byte
        # If following characters are standalone semicolons, include them.
        while cutoff < len(code_clean) and code_clean[cutoff] == ";":
            cutoff += 1
        return cutoff


def is_match(predicted: str, original_lines: list[str], threshold=0.90) -> bool:
    """
    Backwards-compatible API: returns True/False using prefix structural similarity.
    """
    original = "\n".join(original_lines)
    parser = JavaParser()
    normalizer = StructuralNormalizer()
    comparer = StructuralComparer(parser, normalizer)

    matched = comparer.compare(original, predicted)
    print(f"[Similarity] matched_nodes={matched}")
    return matched > 0

if __name__ == "__main__":
    print("===== Structural Prefix Similarity Test =====")

    gold_lines = [
        "public class A {",
        "    public static void main(String[] args) {",
        "        int x = 1 + 2;",
        "        int y = x * 2;",
        "        System.out.println(y);",
        "    }",
        "}",
    ]

    pred_prefix_good = """
public class A {
    public static void main(String[] args){
        int x = 1+2;
        int y = x*2;
    }
}
"""

    pred_diverge = """
public class C {
    public static void main(String[] args){
        int x = 1 + 2;
        int y = x * 3; // diverges here
        System.out.println(y);
    }
}
"""

    parser = JavaParser()
    normalizer = StructuralNormalizer()
    comparer = StructuralComparer(parser, normalizer)

    gold_code = "\n".join(gold_lines)

    print("\nTest 1: identical structure with different formatting")
    matched1 = comparer.compare(gold_code, pred_prefix_good)
    print(f"Matched nodes: {matched1}")

    print("\nTest 2: diverges mid-program")
    matched2 = comparer.compare(gold_code, pred_diverge)
    print(f"Matched nodes: {matched2}")

    print("\n===== Test Completed =====")
