
import json

import pytest
import yaml

from src.prompt.loader import load_prompt_template
from src.prompt.builder import build_prompt


# ============================================================
# TEST FIXTURES
# ============================================================

VALID_TASKS = [
    "generate",
    "debug",
    "review",
]

REQUIRED_SCHEMA_FIELDS = {
    "task",
    "summary",
    "code",
    "confidence",
}


@pytest.fixture
def prompt_dir(tmp_path):
    """Create temporary prompt templates for testing."""

    templates = {
        "generate": {
            "version": "v1",
            "task": "generate",
            "role": "You are an AI coding assistant.",
            "context": "The user wants to generate code.",
            "task_instruction": "Generate code based on the requirements.",
        },
        "debug": {
            "version": "v1",
            "task": "debug",
            "role": "You are an AI debugging assistant.",
            "context": "The user provides code and an error.",
            "task_instruction": "Analyze and fix the provided code.",
        },
        "review": {
            "version": "v1",
            "task": "review",
            "role": "You are an AI code reviewer.",
            "context": "The user provides source code.",
            "task_instruction": "Review the provided code.",
        },
    }

    for task, template in templates.items():

        task_dir = tmp_path / task
        task_dir.mkdir(parents=True)

        template_path = task_dir / "v1.yaml"

        with template_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            yaml.safe_dump(
                template,
                file,
                allow_unicode=True,
                sort_keys=False,
            )

    return tmp_path


@pytest.fixture
def schema_path(tmp_path):
    """Create a temporary response JSON Schema."""

    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "enum": VALID_TASKS,
            },
            "summary": {
                "type": "string",
                "minLength": 10,
                "maxLength": 500,
            },
            "code": {
                "type": "string",
                "minLength": 20,
                "maxLength": 5000,
            },
            "confidence": {
                "type": "string",
                "enum": ["low", "medium", "high"],
            },
        },
        "required": [
            "task",
            "summary",
            "code",
            "confidence",
        ],
        "additionalProperties": False,
    }

    path = tmp_path / "response_schema.json"

    path.write_text(
        json.dumps(schema, indent=2),
        encoding="utf-8",
    )

    return path


@pytest.fixture
def sample_state():
    """Create a sample PipelineState for testing."""

    return {
        "task": "generate",
        "original_input": "Generate a Python function to calculate discount.",
        "processed_input": "Generate a Python function to calculate discount.",
        "programming_language": "Python",
    }


# ============================================================
# PROMPT LOADER TESTS
# ============================================================

@pytest.mark.parametrize(
    "task",
    VALID_TASKS,
)
def test_load_prompt_template_for_each_task(
    prompt_dir,
    task,
):
    """Test loading prompt templates for all supported tasks."""

    template = load_prompt_template(
        task=task,
        version="v1",
        prompt_dir=prompt_dir,
    )

    assert isinstance(template, dict)
    assert template["task"] == task
    assert template["version"] == "v1"


def test_load_prompt_template_returns_required_fields(
    prompt_dir,
):
    """Test that loaded template contains all required fields."""

    template = load_prompt_template(
        task="generate",
        prompt_dir=prompt_dir,
    )

    required_fields = {
        "version",
        "task",
        "role",
        "context",
        "task_instruction",
    }

    assert required_fields.issubset(template.keys())


def test_load_prompt_template_missing_file(
    prompt_dir,
):
    """Test loading a nonexistent prompt version."""

    with pytest.raises(FileNotFoundError):

        load_prompt_template(
            task="generate",
            version="v2",
            prompt_dir=prompt_dir,
        )


def test_load_prompt_template_invalid_task(
    prompt_dir,
):
    """Test that unsupported tasks are rejected."""

    with pytest.raises(ValueError):

        load_prompt_template(
            task="invalid",
            prompt_dir=prompt_dir,
        )


def test_load_prompt_template_invalid_version(
    prompt_dir,
):
    """Test that invalid version paths are rejected."""

    with pytest.raises(ValueError):

        load_prompt_template(
            task="generate",
            version="../v1",
            prompt_dir=prompt_dir,
        )


def test_load_prompt_template_missing_required_field(
    prompt_dir,
):
    """Test template validation when a field is missing."""

    template_path = prompt_dir / "generate" / "v1.yaml"

    template_path.write_text(
        """
version: "v1"
task: "generate"
role: "AI assistant"
context: "Code generation"
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing required fields"):

        load_prompt_template(
            task="generate",
            prompt_dir=prompt_dir,
        )


def test_load_prompt_template_task_mismatch(
    prompt_dir,
):
    """Test that template task must match requested task."""

    template_path = prompt_dir / "generate" / "v1.yaml"

    template = {
        "version": "v1",
        "task": "debug",
        "role": "AI assistant",
        "context": "Debug code",
        "task_instruction": "Fix code.",
    }

    template_path.write_text(
        yaml.safe_dump(template),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="task mismatch"):

        load_prompt_template(
            task="generate",
            prompt_dir=prompt_dir,
        )


# ============================================================
# PROMPT BUILDER TESTS
# ============================================================

@pytest.mark.parametrize(
    "task",
    VALID_TASKS,
)
def test_build_prompt_for_each_task(
    prompt_dir,
    schema_path,
    sample_state,
    task,
):
    """Test prompt generation for all supported tasks."""

    state = {
        **sample_state,
        "task": task,
    }

    result = build_prompt(
        state=state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    assert result["prompt_version"] == "v1"
    assert result["prompt_template"]
    assert result["final_prompt"]


def test_build_prompt_returns_pipeline_state_fields(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test that builder returns the expected State fields."""

    result = build_prompt(
        state=sample_state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    assert set(result.keys()) == {
        "prompt_version",
        "prompt_template",
        "final_prompt",
    }


def test_build_prompt_contains_role_context_and_instruction(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test that all template sections appear in final prompt."""

    result = build_prompt(
        state=sample_state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    prompt = result["final_prompt"]

    assert "You are an AI coding assistant." in prompt
    assert "The user wants to generate code." in prompt
    assert "Generate code based on the requirements." in prompt


def test_build_prompt_contains_user_request(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test that user input is included in final prompt."""

    result = build_prompt(
        state=sample_state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    assert (
        "Generate a Python function to calculate discount."
        in result["final_prompt"]
    )


def test_build_prompt_prefers_processed_input(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test that redacted input is preferred over original input."""

    state = {
        **sample_state,
        "original_input": "My email is original@example.com",
        "processed_input": "My email is [REDACTED_EMAIL]",
    }

    result = build_prompt(
        state=state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    assert "[REDACTED_EMAIL]" in result["final_prompt"]
    assert "original@example.com" not in result["final_prompt"]


def test_build_prompt_falls_back_to_original_input(
    prompt_dir,
    schema_path,
):
    """Test fallback when processed_input is unavailable."""

    state = {
        "task": "generate",
        "original_input": "Generate a Python calculator function.",
    }

    result = build_prompt(
        state=state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    assert "Generate a Python calculator function." in (
        result["final_prompt"]
    )


def test_build_prompt_contains_programming_language(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test programming language context."""

    result = build_prompt(
        state=sample_state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    assert "Programming language: Python" in result["final_prompt"]


def test_build_prompt_contains_json_schema(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test that the response schema is included in final prompt."""

    result = build_prompt(
        state=sample_state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    prompt = result["final_prompt"]

    for field in REQUIRED_SCHEMA_FIELDS:
        assert f'"{field}"' in prompt

    assert '"additionalProperties": false' in prompt


def test_build_prompt_contains_json_output_requirements(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test JSON output constraints."""

    result = build_prompt(
        state=sample_state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    prompt = result["final_prompt"]

    assert "ONLY valid raw JSON" in prompt
    assert "Do not include Markdown code fences" in prompt
    assert "Follow the JSON Schema exactly" in prompt


def test_build_prompt_user_request_is_last_section(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test that user request is placed after schema requirements."""

    result = build_prompt(
        state=sample_state,
        prompt_dir=prompt_dir,
        schema_path=schema_path,
    )

    prompt = result["final_prompt"]

    assert prompt.endswith(
        "User request:\n"
        "Generate a Python function to calculate discount."
    )


def test_build_prompt_invalid_task(
    prompt_dir,
    schema_path,
    sample_state,
):
    """Test that invalid tasks are rejected."""

    state = {
        **sample_state,
        "task": "invalid",
    }

    with pytest.raises(ValueError):

        build_prompt(
            state=state,
            prompt_dir=prompt_dir,
            schema_path=schema_path,
        )


def test_build_prompt_missing_user_input(
    prompt_dir,
    schema_path,
):
    """Test that missing user input is rejected."""

    state = {
        "task": "generate",
        "original_input": "",
        "processed_input": "",
    }

    with pytest.raises(ValueError):

        build_prompt(
            state=state,
            prompt_dir=prompt_dir,
            schema_path=schema_path,
        )


def test_build_prompt_missing_schema(
    prompt_dir,
    sample_state,
    tmp_path,
):
    """Test handling of a nonexistent JSON Schema."""

    missing_schema = tmp_path / "missing_schema.json"

    with pytest.raises(FileNotFoundError):

        build_prompt(
            state=sample_state,
            prompt_dir=prompt_dir,
            schema_path=missing_schema,
        )


def test_build_prompt_invalid_schema(
    prompt_dir,
    sample_state,
    tmp_path,
):
    """Test that incomplete response schemas are rejected."""

    invalid_schema = tmp_path / "invalid_schema.json"

    invalid_schema.write_text(
        json.dumps({
            "type": "object",
            "properties": {
                "task": {"type": "string"},
            },
        }),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):

        build_prompt(
            state=sample_state,
            prompt_dir=prompt_dir,
            schema_path=invalid_schema,
        )
