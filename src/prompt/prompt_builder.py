
from pathlib import Path

PROMPT_ROOT = Path(__file__).resolve().parents[2] / "prompts"

def build_prompt(task_type: str, language: str, request_text: str) -> tuple[str, str]:
    task = task_type.lower()
    if task not in {"debug", "review", "generate"}:
        raise ValueError(f"Unsupported task type: {task_type}")
    template_path = PROMPT_ROOT / task / "v1.txt"
    template = template_path.read_text(encoding="utf-8")
    prompt = template.format(language=language, request_text=request_text)
    return prompt, f"{task}/v1"
