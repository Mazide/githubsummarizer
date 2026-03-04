import json
import logging

from openai import OpenAI

log = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, api_key: str, model: str, base_url: str):
        if not api_key:
            raise ValueError("LLM_API_KEY / NEBIUS_API_KEY is not set")
        self.model = model
        self._client = OpenAI(api_key=api_key, base_url=base_url)

    def complete_json(self, prompt: str) -> str:
        log.debug("calling LLM model=%s", self.model)
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a senior software engineer writing concise project documentation. "
                        "Always respond with strictly valid JSON and nothing else."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        text = response.choices[0].message.content or ""
        log.debug("LLM response length: %d chars", len(text))
        return text


def parse_llm_json(text: str) -> dict:
    """Parse JSON from LLM response, robust to thinking tags and markdown fences."""
    import re
    text = text.strip()

    # strip Qwen3 / DeepSeek thinking blocks: <think>...</think>
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    # strip markdown fences
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # find first { ... } block
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise ValueError(f"LLM did not return valid JSON. Raw: {text[:200]}")
