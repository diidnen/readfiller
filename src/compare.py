from pathlib import Path

from tree_sitter import Language, Parser
from zss import Node, simple_distance

try:
    # Try to use the installed tree-sitter-java package (preferred method)
    from tree_sitter_java import language
    JAVA_LANGUAGE = Language(language())
except ImportError:
    # Fallback to building from source (for older tree-sitter versions)
    ROOT_DIR = Path(__file__).resolve().parent.parent
    BUILD_DIR = ROOT_DIR / "build"
    LANG_SO_PATH = BUILD_DIR / "java.so"
    GRAMMAR_DIR = ROOT_DIR / "tree-sitter-java"

    def load_java_language() -> Language:
        """
        Build the tree-sitter Java parser on demand so we don't keep compiled
        artifacts in the repo.
        """
        BUILD_DIR.mkdir(exist_ok=True)
        if not LANG_SO_PATH.exists():
            Language.build_library(str(LANG_SO_PATH), [str(GRAMMAR_DIR)])
        return Language(str(LANG_SO_PATH), "java")
    
    JAVA_LANGUAGE = load_java_language()


parser = Parser()
parser.language = JAVA_LANGUAGE


def parse_java(code: str):
    return parser.parse(code.encode("utf-8")).root_node

def ts_to_zss(node):
    znode = Node(node.type)
    for child in node.children:
        zchild = ts_to_zss(child)
        znode.addkid(zchild)
    return znode


def node_size(znode: Node) -> int:
    total = 1
    for child in znode.children:
        total += node_size(child)
    return total


def tree_edit_similarity(tree_pred, tree_gold):
    z1 = ts_to_zss(tree_pred)
    z2 = ts_to_zss(tree_gold)

    # Tree Edit Distance (TED)
    dist = simple_distance(z1, z2)

    # Normalization
    size1 = node_size(z1)
    size2 = node_size(z2)
    max_size = max(size1, size2)

    if max_size == 0:
        return 1.0

    sim = 1 - dist / max_size
    return max(sim, 0.0)

def is_match(predicted: str, original_lines: list[str], threshold=0.90, logger=None) -> bool:
    original = "\n".join(original_lines)

    try:
        ast_pred = parse_java(predicted)
        ast_gold = parse_java(original)
    except Exception:
        return False

    sim = tree_edit_similarity(ast_pred, ast_gold)
    
    # 使用 logger 输出（如果提供），否则使用 print
    if logger:
        logger.debug(f"[Similarity] TED similarity = {sim:.4f}")
    else:
        print(f"[Similarity] TED similarity = {sim:.4f}")

    return sim >= threshold

if __name__ == "__main__":
    print("===== Tree-sitter AST Matching Test =====")

    gold = [
        "public class A {",
        "    public static void main(String[] args) {",
        "        int x = 1 + 2;",
        "    }",
        "}",
    ]

    pred_good = """
public class A {
    public static void main(String[] args){
        int x = 1+2;
    }
}
"""

    pred_bad = """
public class C {
    public static void main(String[] args){
        int zzz = 10+30+g;   // different expression
    }
}
"""

    print("\nTest 1: identical code with different formatting")
    print("Expected: True")
    print("Actual:", is_match(pred_good, gold))

    print("\nTest 2: different code")
    print("Expected: False")
    print("Actual:", is_match(pred_bad, gold))

    print("\n===== Test Completed =====")
