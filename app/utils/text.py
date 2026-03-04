import re

BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".pdf",
    ".zip", ".tar", ".gz", ".7z", ".rar", ".dmg", ".exe", ".bin", ".so",
    ".mp4", ".mov", ".avi", ".mp3", ".wav", ".ttf", ".otf", ".woff", ".woff2",
    ".pyc", ".pyo", ".class", ".o", ".a", ".lib", ".dll",
    # firmware / disk images / compiled blobs
    ".dat", ".elf", ".img", ".iso", ".deb", ".rpm", ".dtb",
    # documents / data
    ".djvu", ".xlsx", ".xls", ".db", ".sqlite", ".sqlite3",
    # mobile
    ".apk", ".ipa",
}

# Matches split archives / numbered file chunks: file.pdf.1, file.zip.001, file.part2, etc.
_SPLIT_FILE_RE = re.compile(r"\.(pdf|zip|tar|gz|7z|rar|bin|exe)\.\d+$|\.(part\d+|\d{3,})$")


def is_binary_path(path: str) -> bool:
    lower = path.lower()
    return any(lower.endswith(ext) for ext in BINARY_EXTS) or bool(_SPLIT_FILE_RE.search(lower))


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
