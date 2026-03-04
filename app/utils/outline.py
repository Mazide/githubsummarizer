import re

# Extensions that get outline extraction
_OUTLINE_EXTS = {
    ".py", ".pyi",
    ".js", ".jsx", ".mjs", ".cjs",
    ".ts", ".tsx",
    ".go",
    ".java",
    ".kt", ".kts",
    ".rs",
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp",
    ".cs",
    ".swift",
    ".rb",
    ".php",
    ".scala",
    ".ex", ".exs",
}

# Extensions to keep fully (short structured files)
_KEEP_FULL_EXTS = {
    ".toml", ".json", ".yaml", ".yml",
    ".md", ".rst", ".txt",
    ".env", ".cfg", ".ini", ".conf",
    "dockerfile", "makefile", "justfile",
}

# Patterns per language: lines matching any pattern are kept
_PATTERNS: dict[str, list[str]] = {
    ".py": [
        r"^\s*(import|from)\s+",
        r"^\s*(async\s+)?(def|class)\s+\w+",
        r"^\s*@\w+",                          # decorators
    ],
    ".js": [
        r"^\s*(import|export|require)\s*",
        r"^\s*(export\s+)?(default\s+)?(async\s+)?(function\s*\*?\s*\w+|class\s+\w+)",
        r"^\s*(export\s+)?(const|let|var)\s+\w+\s*=\s*(async\s+)?(\(|function)",
        r"^\s*(export\s+)?(interface|type|enum)\s+\w+",
    ],
    ".ts": [
        r"^\s*(import|export)\s+",
        r"^\s*(export\s+)?(default\s+)?(abstract\s+)?(async\s+)?(class|function\s*\*?\s*\w+)\s*",
        r"^\s*(export\s+)?(const|let|var)\s+\w+\s*=\s*(async\s+)?(\(|function)",
        r"^\s*(export\s+)?(interface|type|enum|namespace|module|declare)\s+\w+",
        r"^\s*(public|private|protected|static|readonly|abstract|override).*\(",
    ],
    ".go": [
        r"^\s*(import|package)\s+",
        r"^\s*func\s+(\(\w+\s+\*?\w+\)\s+)?\w+\s*\(",
        r"^\s*type\s+\w+\s+(struct|interface)",
        r"^\s*var\s+\w+",
        r"^\s*const\s+\w+",
    ],
    ".java": [
        r"^\s*(import|package)\s+",
        r"^\s*(public|private|protected|static|abstract|final|sealed).*\s+(class|interface|enum|record)\s+\w+",
        r"^\s*(public|private|protected|static|abstract|final|synchronized|native|default).*\w+\s*\(",
        r"^\s*@\w+",
    ],
    ".kt": [
        r"^\s*(import|package)\s+",
        r"^\s*(public|private|protected|internal|open|abstract|data|sealed|inline)?\s*(class|interface|object|enum class|fun)\s+\w+",
        r"^\s*(override|suspend)?\s*fun\s+\w+",
        r"^\s*(val|var)\s+\w+",
    ],
    ".rs": [
        r"^\s*(use|mod|extern crate)\s+",
        r"^\s*(pub(\([\w:]+\))?\s+)?(async\s+)?(fn|struct|enum|trait|impl|type|const|static|macro_rules!)\s+\w+",
    ],
    ".c": [
        r"^\s*#\s*(include|define|pragma)\s+",
        r"^\w[\w\s\*]+\w\s*\([^;]*$",         # function definition (no semicolon = definition not declaration)
        r"^\s*(struct|enum|union|typedef)\s+\w+",
    ],
    ".cpp": [
        r"^\s*#\s*(include|define|pragma)\s+",
        r"^\s*(class|struct|enum|union|namespace|template)\s+\w+",
        r"^\w[\w\s\*:<>]+\w\s*\([^;]*$",
    ],
    ".cs": [
        r"^\s*(using|namespace)\s+",
        r"^\s*(public|private|protected|internal|static|abstract|sealed|partial|virtual|override).*\s+(class|interface|struct|enum|record|delegate)\s+\w+",
        r"^\s*(public|private|protected|internal|static|abstract|virtual|override|async).*\w+\s*\(",
        r"^\s*\[[\w\(]",                       # attributes
    ],
    ".swift": [
        r"^\s*(import)\s+",
        r"^\s*(public|private|internal|open|fileprivate|final|override|static|class)?\s*(class|struct|enum|protocol|extension|actor)\s+\w+",
        r"^\s*(public|private|internal|open|fileprivate|final|override|static|class|mutating|async)?\s*func\s+\w+",
        r"^\s*(public|private|internal|open|fileprivate|static|lazy)?\s*(var|let)\s+\w+",
        r"^\s*@\w+",
    ],
    ".rb": [
        r"^\s*(require|require_relative|include|extend|prepend)\s+",
        r"^\s*(class|module)\s+\w+",
        r"^\s*(def\s+\w+|attr_accessor|attr_reader|attr_writer)",
    ],
    ".php": [
        r"^\s*(use|namespace|require|include|require_once|include_once)\s+",
        r"^\s*(public|private|protected|static|abstract|final)?\s*(class|interface|trait|abstract class|function)\s+\w+",
        r"^\s*(public|private|protected|static|abstract).*function\s+\w+",
    ],
    ".scala": [
        r"^\s*(import|package)\s+",
        r"^\s*(case\s+)?(class|object|trait|abstract class|type)\s+\w+",
        r"^\s*(def|val|var)\s+\w+",
    ],
    ".ex": [
        r"^\s*(import|alias|use|require)\s+",
        r"^\s*(def|defp|defmodule|defprotocol|defimpl|defstruct|defmacro)\s+\w+",
    ],
}

# aliases
_PATTERNS[".pyi"] = _PATTERNS[".py"]
_PATTERNS[".jsx"] = _PATTERNS[".js"]
_PATTERNS[".mjs"] = _PATTERNS[".js"]
_PATTERNS[".cjs"] = _PATTERNS[".js"]
_PATTERNS[".tsx"] = _PATTERNS[".ts"]
_PATTERNS[".h"] = _PATTERNS[".c"]
_PATTERNS[".cc"] = _PATTERNS[".cpp"]
_PATTERNS[".cxx"] = _PATTERNS[".cpp"]
_PATTERNS[".hpp"] = _PATTERNS[".cpp"]
_PATTERNS[".kts"] = _PATTERNS[".kt"]
_PATTERNS[".exs"] = _PATTERNS[".ex"]


def _ext(path: str) -> str:
    lower = path.lower()
    base = lower.split("/")[-1]
    if "." not in base:
        return base  # e.g. "dockerfile", "makefile"
    return "." + base.rsplit(".", 1)[-1]


def extract_outline(path: str, content: str) -> str:
    """
    Return a condensed version of a file:
    - Config/docs: full content
    - Code with known patterns: outline (imports + signatures)
    - Everything else: original content (caller handles truncation)
    """
    ext = _ext(path)

    # README and docs: only the beginning matters (description, features, install)
    if ext in {".md", ".rst", ".txt"}:
        return content  # caller will head-truncate via truncate_to_tokens

    if ext in _KEEP_FULL_EXTS:
        return content

    patterns = _PATTERNS.get(ext)
    if not patterns:
        return content  # fallback: caller will truncate

    compiled = [re.compile(p) for p in patterns]
    lines = content.splitlines()
    result: list[str] = []
    skipping = False

    for line in lines:
        if any(rx.search(line) for rx in compiled):
            if skipping:
                result.append("    ...")
                skipping = False
            result.append(line)
        else:
            skipping = True

    if skipping:
        result.append("    ...")

    return "\n".join(result)
