import re

BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".pdf",
    ".zip", ".tar", ".gz", ".7z", ".rar", ".dmg", ".exe", ".bin", ".so",
    ".mp4", ".mov", ".avi", ".mp3", ".wav", ".ttf", ".otf", ".woff", ".woff2",
    ".pyc", ".pyo", ".class", ".o", ".a", ".lib", ".dll",
}


def is_binary_path(path: str) -> bool:
    lower = path.lower()
    return any(lower.endswith(ext) for ext in BINARY_EXTS)


def truncate_middle(text: str, limit: int) -> str:
    """Keep head and tail of a file, mark truncated middle."""
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    half = max(1, limit // 2)
    return text[:half] + "\n... [truncated] ...\n" + text[-half:]


def normalize_whitespace(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\n{4,}", "\n\n\n", s)
    return s
