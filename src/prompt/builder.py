
import json
from pathlib import Path
from typing import Any

from src.graph.state import PipelineState
from src.prompt.loader import (
    PROJECT_ROOT,
    load_prompt_template,
)
from src.validator.schemas import load_response_schema


# ============================================================
# PROMPT BUILDER CONFIGURATION
# ============================================================

DEFAULT_PROMPT_VERSION = "v1"

DEFAULT_SCHEMA_PATH = (
    PROJECT_ROOT / "schemas" / "response_schema.json"
)

VALID_TASKS = {
    "generate",
    "debug",
    "review",
}


# ============================================================
# INPUT VALIDATION HELPERS
# ============================================================

def _get_user_input(state: PipelineState) -> str:
    """
    Get the input that will be sent to the LLM.

    Prefer processed_input because it may contain redacted data.
    Fall back to original_input when redaction has not been performed.
    """

    processed_input = state.get("processed_input")

    if isinstance(processed_input, str) and processed_input.strip():
        return processed_input

    original_input = state.get("original_input")

    if isinstance(original_input, str) and original_input.strip():
        return original_input

    raise ValueError(
        "No valid user input available for prompt construction."
    )


def _validate_task(task: Any) -> str:
    """Validate the requested prompt task."""

    if not isinstance(task, str) or task not in VALID_TASKS:
        raise ValueError(
            "Invalid task. Supported tasks: generate, debug, review."
        )

    return task


def _get_programming_language(
    state: PipelineState,
) -> str | None:
    """Get the programming language from PipelineState."""

    language = state.get("programming_language")

    if language is None:
        return None

    if not isinstance(language, str):
        raise ValueError(
            "programming_language must be a string."
        )

    return language.strip() or None


# ============================================================
# SCHEMA LOADING
# ============================================================

# def _load_response_schema(
#     schema_path: Path,
# ) -> dict[str, Any]:
#     """
#     Load the unified JSON Schema used by the pipeline.

#     Raises:
#         FileNotFoundError: If the schema file does not exist.
#         ValueError: If the schema is invalid or not a JSON object.
#         json.JSONDecodeError: If the JSON content cannot be parsed.
#     """

#     if not schema_path.is_file():
#         raise FileNotFoundError(
#             f"Response schema not found: {schema_path}"
#         )

#     with schema_path.open(
#         "r",
#         encoding="utf-8",
#     ) as file:
#         schema = json.load(file)

#     if not isinstance(schema, dict):
#         raise ValueError(
#             "Response schema must be a JSON object."
#         )

#     required_fields = {
#         "task",
#         "summary",
#         "code",
#         "issues",
#         "confidence",
#     }

#     schema_properties = schema.get("properties")

#     if not isinstance(schema_properties, dict):
#         raise ValueError(
#             "Response schema must define a properties object."
#         )

#     if not required_fields.issubset(schema_properties):
#         raise ValueError(
#             "Response schema is missing required properties."
#         )

#     if set(schema.get("required", [])) != required_fields:
#         raise ValueError(
#             "Response schema must require task, summary, code, issues, and confidence."
#         )

#     if schema.get("additionalProperties") is not False:
#         raise ValueError(
#             "Response schema must disable additional properties."
#         )

#     return schema


# ============================================================
# PROMPT COMPOSITION
# ============================================================

def _compose_prompt(
    template: dict[str, Any],
    user_input: str,
    schema: dict[str, Any],
    programming_language: str | None = None,
) -> str:
    """
    Combine prompt template, user request and JSON Schema rules.

    The JSON Schema is included directly in the prompt
    to provide a consistent output contract for all tasks.
    """

    # --------------------------------------------------------
    # 1. Extract template sections
    # --------------------------------------------------------

    role = template["role"].strip()
    context = template["context"].strip()
    task_instruction = template["task_instruction"].strip()

    # --------------------------------------------------------
    # 2. Build programming language context
    # --------------------------------------------------------

    language_context = ""

    if programming_language:
        language_context = (
            f"\nProgramming language: {programming_language}\n"
        )

    # --------------------------------------------------------
    # 3. Serialize JSON Schema
    # --------------------------------------------------------

    schema_content = json.dumps(
        schema,
        ensure_ascii=False,
        indent=2,
    )

    # --------------------------------------------------------
    # 4. Compose final prompt
    # --------------------------------------------------------

    final_prompt = f"""
Role:
{role}

Context:
{context}
{language_context}
Task:
{task_instruction}

Output requirements:
- Return ONLY valid raw JSON.
- Do not include Markdown code fences.
- Do not include explanations outside the JSON object.
- Use double quotes for all JSON keys and string values.
- Follow the JSON Schema exactly.
- Do not add fields that are not defined in the schema.
- Do not claim that code has been executed or tested unless this is verified.

Required JSON Schema:
{schema_content}

User request:
{user_input}
""".strip()

    return final_prompt


# ============================================================
# MAIN PROMPT BUILDER FUNCTION
# ============================================================

def build_prompt(
    state: PipelineState,
    prompt_version: str = DEFAULT_PROMPT_VERSION,
    prompt_dir: Path | None = None,
    schema_path: Path | None = None,
) -> dict[str, Any]:
    """
    Build the complete prompt from PipelineState.

    This function performs:
        1. Task validation.
        2. User input extraction.
        3. Prompt template loading.
        4. Response schema loading.
        5. Prompt composition.
        6. PipelineState update construction.

    Returns partial updates for PipelineState.

    This module does not perform:
        - Input validation.
        - Sensitive data detection or redaction.
        - LLM execution.
        - JSON response validation.
        - QA/QC code analysis.
    """

    # --------------------------------------------------------
    # 1. Validate task
    # --------------------------------------------------------

    task = _validate_task(
        state.get("task")
    )

    # --------------------------------------------------------
    # 2. Extract user input
    # --------------------------------------------------------

    user_input = _get_user_input(state)

    # --------------------------------------------------------
    # 3. Get programming language
    # --------------------------------------------------------

    programming_language = _get_programming_language(
        state
    )

    # --------------------------------------------------------
    # 4. Load prompt template
    # --------------------------------------------------------

    template = load_prompt_template(
        task=task,
        version=prompt_version,
        prompt_dir=prompt_dir,
    )

    # --------------------------------------------------------
    # 5. Load response schema
    # --------------------------------------------------------

    current_schema_path = (
        Path(schema_path)
        if schema_path is not None
        else DEFAULT_SCHEMA_PATH
    )

    schema = load_response_schema(
        current_schema_path
    )

    # --------------------------------------------------------
    # 6. Build final prompt
    # --------------------------------------------------------

    final_prompt = _compose_prompt(
        template=template,
        user_input=user_input,
        schema=schema,
        programming_language=programming_language,
    )

    # --------------------------------------------------------
    # 7. Build partial PipelineState update
    # --------------------------------------------------------

    return {
        "prompt_version": template["version"],
        "prompt_template": template["task_instruction"],
        "final_prompt": final_prompt,
    }
