import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_env_file():
    project_root = Path(__file__).resolve().parents[2]
    env_file = project_root / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        striped = line.strip()
        if not striped or striped.startswith("#") or "=" not in striped:
            continue
        key, value = striped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file()


PROMPT_FILE = Path(__file__).with_name("system_prompt.txt")
DEFAULT_PROMPT = (
    PROMPT_FILE.read_text(encoding="utf-8").strip()
    if PROMPT_FILE.exists()
    else "Answer the user's message with a single, direct factual response and stop after the first complete sentence."
)


@dataclass(frozen=True)
class AgentConfig:
    system_prompt: str = field(default_factory=lambda: DEFAULT_PROMPT)
    openai_model: str = "gpt-4o-mini"
    openai_api_key: str = os.environ.get("OPENAI_API_KEY", "")
    temperature: float = 0.7
    fallback_reply: str = "I heard you, but I glitched. Say it again?"
    voice: str = "af_heart"
    input_sample_rate: int = 16000
    output_sample_rate: int = 24000
    record_seconds: int = 30


DEFAULT_CONFIG = AgentConfig()
