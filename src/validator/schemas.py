
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


# ============================================================
# SCHEMA CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_SCHEMA_PATH = (
    PROJECT_ROOT / "schemas" / "response_schema.json"
)

SUPPORTED_SCHEMA_VERSION = Draft202012Validator

REQUIRED_RESPONSE_FIELDS = {
    "task",
    "summary",
    "code",
    "issues",
    "confidence",
}


# ============================================================
# SCHEMA LOADING
# ============================================================

@lru_cache(maxsize=8)
def _load_schema_from_path(
    schema_path: str,
) -> dict[str, Any]:
    """
    Load and validate the JSON Schema from a file.

    The loaded schema is cached to avoid repeatedly reading
    and validating the same schema during pipeline execution.

    Args:
        schema_path: Absolute or relative schema file path.

    Returns:
        Parsed JSON Schema dictionary.

    Raises:
        FileNotFoundError: If the schema file does not exist.
        ValueError: If the schema structure is invalid.
        json.JSONDecodeError: If the file contains invalid JSON.
    """

    import json

    path = Path(schema_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Response schema not found: {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        schema = json.load(file)

    if not isinstance(schema, dict):
        raise ValueError(
            "Response schema must be a JSON object."
        )

    return schema


def load_response_schema(
    schema_path: Path | None = None,
) -> dict[str, Any]:
    """
    Load the unified response JSON Schema.

    Args:
        schema_path: Optional custom schema path.
            Defaults to schemas/response_schema.json.

    Returns:
        Validated JSON Schema dictionary.

    Raises:
        FileNotFoundError: If the schema file does not exist.
        ValueError: If the schema is structurally invalid.
    """

    current_path = (
        Path(schema_path)
        if schema_path is not None
        else DEFAULT_SCHEMA_PATH
    )

    schema = _load_schema_from_path(
        str(current_path.resolve())
    )

    # --------------------------------------------------------
    # 1. Validate JSON Schema specification
    # --------------------------------------------------------

    try:
        SUPPORTED_SCHEMA_VERSION.check_schema(schema)

    except Exception as exc:
        raise ValueError(
            f"Invalid JSON Schema definition: {exc}"
        ) from exc

    # --------------------------------------------------------
    # 2. Validate required response fields
    # --------------------------------------------------------

    properties = schema.get("properties")

    if not isinstance(properties, dict):
        raise ValueError(
            "Response schema must define a properties object."
        )

    if not REQUIRED_RESPONSE_FIELDS.issubset(properties):
        raise ValueError(
            "Response schema is missing required properties."
        )

    required_fields = schema.get("required")

    if (
        not isinstance(required_fields, list)
        or set(required_fields) != REQUIRED_RESPONSE_FIELDS
    ):
        raise ValueError(
            "Response schema must require task, summary, "
            "code, issues, and confidence."
        )

    # --------------------------------------------------------
    # 3. Validate additional properties configuration
    # --------------------------------------------------------

    if schema.get("additionalProperties") is not False:
        raise ValueError(
            "Response schema must disable additional properties."
        )

    issues_schema = properties.get("issues")

    if not isinstance(issues_schema, dict):
        raise ValueError(
            "Response schema must define issues as an object."
        )

    issue_items = issues_schema.get("items")

    if (
        not isinstance(issue_items, dict)
        or issue_items.get("additionalProperties") is not False
    ):
        raise ValueError(
            "Issue schema must disable additional properties."
        )

    return schema


# ============================================================
# JSON SCHEMA VALIDATOR
# ============================================================

@lru_cache(maxsize=8)
def _create_validator(
    schema_path: str,
) -> Draft202012Validator:
    """
    Create a reusable JSON Schema validator.

    Args:
        schema_path: Absolute schema file path.

    Returns:
        Draft202012Validator instance.
    """

    schema = load_response_schema(
        Path(schema_path)
    )

    return Draft202012Validator(schema)


def get_response_validator(
    schema_path: Path | None = None,
) -> Draft202012Validator:
    """
    Get the validator for the unified AI response schema.

    Args:
        schema_path: Optional custom schema path.

    Returns:
        Reusable Draft202012Validator instance.
    """

    current_path = (
        Path(schema_path)
        if schema_path is not None
        else DEFAULT_SCHEMA_PATH
    )

    return _create_validator(
        str(current_path.resolve())
    )


# ============================================================
# RESPONSE VALIDATION HELPER
# ============================================================

def validate_response_schema(
    response: Any,
    schema_path: Path | None = None,
) -> list[str]:
    """
    Validate an AI response against the unified JSON Schema.

    Args:
        response: Parsed JSON response.
        schema_path: Optional custom schema path.

    Returns:
        List of validation error messages.
        Empty list means the response is valid.
    """

    validator = get_response_validator(schema_path)

    errors = sorted(
        validator.iter_errors(response),
        key=lambda error: (
            tuple(str(part) for part in error.absolute_path),
            error.message,
        ),
    )

    validation_errors: list[str] = []

    for error in errors:
        field_path = ".".join(
            str(part)
            for part in error.absolute_path
        )

        location = (
            field_path
            if field_path
            else "response"
        )

        validation_errors.append(
            f"{location}: {error.message}"
        )

    return validation_errors
