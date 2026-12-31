
from pathlib import Path
from typing import Any

import yaml

from src.graph.state import TaskType


# ============================================================
# PROMPT LOADER CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_PROMPT_DIR = PROJECT_ROOT / "prompts"

REQUIRED_FIELDS = {
    "version",
    "task",
    "role",
    "context",
    "task_instruction",
}

VALID_TASKS = {
    "generate",
    "debug",
    "review",
}


# ============================================================
# PATH RESOLUTION
# ============================================================

def _get_prompt_path(
    task: TaskType,
    version: str,
    prompt_dir: Path,
) -> Path:
    """Build the path to a specific prompt template."""

    return prompt_dir / task / f"{version}.yaml"


# ============================================================
# TEMPLATE VALIDATION
# ============================================================

def _validate_template(
    template: Any,
    expected_task: str,
    expected_version: str,
) -> None:
    """
    Validate the structure and metadata of a prompt template.

    Raises:
        ValueError: If the template structure or metadata is invalid.
    """

    if not isinstance(template, dict):
        raise ValueError(
            "Prompt template must be a YAML mapping."
        )

    missing_fields = REQUIRED_FIELDS - set(template.keys())

    if missing_fields:
        raise ValueError(
            f"Prompt template is missing required fields: "
            f"{sorted(missing_fields)}"
        )

    for field in REQUIRED_FIELDS:
        value = template[field]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Prompt template field '{field}' "
                "must be a non-empty string."
            )

    if template["task"] not in VALID_TASKS:
        raise ValueError(
            f"Unsupported task in prompt template: "
            f"{template['task']}"
        )

    if template["task"] != expected_task:
        raise ValueError(
            f"Prompt task mismatch. Expected '{expected_task}', "
            f"got '{template['task']}'."
        )

    if template["version"] != expected_version:
        raise ValueError(
            f"Prompt version mismatch. Expected '{expected_version}', "
            f"got '{template['version']}'."
        )


# ============================================================
# MAIN LOADER FUNCTION
# ============================================================

def load_prompt_template(
    task: TaskType,
    version: str = "v1",
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Load a prompt template from a YAML file.

    Args:
        task: Prompt category (generate, debug, review).
        version: Prompt version, such as v1 or v2.
        prompt_dir: Optional custom prompt directory.

    Returns:
        A validated prompt template dictionary.

    Raises:
        ValueError: If task or template content is invalid.
        FileNotFoundError: If the requested prompt file does not exist.
        yaml.YAMLError: If the YAML file cannot be parsed.
    """

    # --------------------------------------------------------
    # 1. Validate loader arguments
    # --------------------------------------------------------

    if not isinstance(task, str) or task not in VALID_TASKS:
        raise ValueError(
            "Invalid task. Supported tasks: generate, debug, review."
        )

    if (
        not isinstance(version, str)
        or not version.strip()
        or Path(version).name != version
        or version in {".", ".."}
    ):
        raise ValueError(
            "Prompt version must be a valid filename identifier."
        )

    # --------------------------------------------------------
    # 2. Resolve prompt directory
    # --------------------------------------------------------

    base_dir = (
        Path(prompt_dir)
        if prompt_dir is not None
        else DEFAULT_PROMPT_DIR
    )

    prompt_path = _get_prompt_path(
        task=task,
        version=version,
        prompt_dir=base_dir,
    )

    # --------------------------------------------------------
    # 3. Check file existence
    # --------------------------------------------------------

    if not prompt_path.is_file():
        raise FileNotFoundError(
            f"Prompt template not found: {prompt_path}"
        )

    # --------------------------------------------------------
    # 4. Load YAML template
    # --------------------------------------------------------

    with prompt_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        template = yaml.safe_load(file)

    # --------------------------------------------------------
    # 5. Validate loaded template
    # --------------------------------------------------------

    _validate_template(
        template=template,
        expected_task=task,
        expected_version=version,
    )

    return template
