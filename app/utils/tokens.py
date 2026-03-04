import tiktoken

# cl100k_base is a good approximation for modern models (Qwen, Llama, DeepSeek, etc.)
_enc = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_enc.encode(text, disallowed_special=()))


def truncate_to_tokens(text: str, limit: int) -> str:
    """Truncate text to token limit, preserving head and tail."""
    tokens = _enc.encode(text, disallowed_special=())
    if len(tokens) <= limit:
        return text
    half = max(1, limit // 2)
    head = _enc.decode(tokens[:half])
    tail = _enc.decode(tokens[-half:])
    return head + "\n... [truncated] ...\n" + tail
