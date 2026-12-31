
from pathlib import Path
import re

import streamlit as st
import yaml


st.title("📚 Prompt Library")
st.caption("Manage and maintain versioned prompt templates")

st.divider()


# ============================================================
# PROMPT DIRECTORY
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROMPT_ROOT = PROJECT_ROOT / "prompts"

TASKS = [
    "generate",
    "debug",
    "review",
]


def list_prompt_files(task: str) -> list[Path]:
    """Return YAML prompt files for a task."""
    task_dir = PROMPT_ROOT / task

    if not task_dir.exists():
        return []

    return sorted(
        [
            path
            for path in task_dir.iterdir()
            if path.is_file()
            and path.suffix.lower() in {".yaml", ".yml"}
        ]
    )


def load_prompt_file(path: Path) -> str:
    """Read prompt file content."""
    return path.read_text(encoding="utf-8")


def validate_yaml_content(content: str) -> tuple[bool, str]:
    """Validate YAML syntax."""
    try:
        parsed = yaml.safe_load(content)

        if not isinstance(parsed, dict):
            return False, "Prompt YAML must contain a mapping/object."

        return True, "Valid YAML."

    except yaml.YAMLError as exc:
        return False, str(exc)


def save_prompt_file(
    path: Path,
    content: str,
) -> None:
    """Save prompt content to an existing prompt file."""
    valid, message = validate_yaml_content(content)

    if not valid:
        raise ValueError(message)

    path.write_text(
        content,
        encoding="utf-8",
    )


def create_prompt_version(
    task: str,
    filename: str,
    content: str,
) -> Path:
    """Create a new versioned YAML prompt file."""
    if not re.fullmatch(
        r"[a-zA-Z0-9_-]+",
        filename,
    ):
        raise ValueError("Invalid prompt filename.")

    valid, message = validate_yaml_content(content)

    if not valid:
        raise ValueError(message)

    task_dir = PROMPT_ROOT / task
    task_dir.mkdir(parents=True, exist_ok=True)

    new_path = task_dir / f"{filename}.yaml"

    if new_path.exists():
        raise FileExistsError(
            "Prompt version already exists."
        )

    new_path.write_text(
        content,
        encoding="utf-8",
    )

    return new_path


# ============================================================
# SELECT TASK AND PROMPT
# ============================================================

task = st.selectbox(
    "Select Task",
    TASKS,
)

prompt_files = list_prompt_files(task)

if not prompt_files:
    st.warning(
        f"No YAML prompt files found for task '{task}'."
    )
    st.stop()


selected_path = st.selectbox(
    "Select Prompt Version",
    prompt_files,
    format_func=lambda path: path.name,
)


# ============================================================
# PROMPT EDITOR
# ============================================================

try:
    original_content = load_prompt_file(selected_path)
except OSError as exc:
    st.error(f"Cannot read prompt: {exc}")
    st.stop()


st.subheader("Prompt Editor")

edited_content = st.text_area(
    "YAML Content",
    value=original_content,
    height=450,
    key=f"prompt_editor_{selected_path}",
)

valid, validation_message = validate_yaml_content(
    edited_content
)

if valid:
    st.success(validation_message)
else:
    st.error(validation_message)


# ============================================================
# SAVE EXISTING PROMPT
# ============================================================

if st.button(
    "Save Changes",
    disabled=not valid,
    type="primary",
):
    try:
        save_prompt_file(
            selected_path,
            edited_content,
        )

        st.success("Prompt saved successfully.")
        st.rerun()

    except Exception as exc:
        st.error(f"Cannot save prompt: {exc}")


# ============================================================
# CREATE NEW VERSION
# ============================================================

st.divider()
st.subheader("Create New Prompt Version")

new_filename = st.text_input(
    "New filename (without .yaml)",
    placeholder="v3",
)

if st.button(
    "Create New Version",
    disabled=not valid or not new_filename.strip(),
):
    try:
        new_path = create_prompt_version(
            task=task,
            filename=new_filename.strip(),
            content=edited_content,
        )

        st.success(
            f"Created new prompt: {new_path.name}"
        )

    except Exception as exc:
        st.error(f"Cannot create prompt version: {exc}")


# ============================================================
# YAML PREVIEW
# ============================================================

st.divider()
st.subheader("Parsed YAML Preview")

if valid:
    try:
        parsed = yaml.safe_load(edited_content)
        st.json(parsed)
    except yaml.YAMLError as exc:
        st.error(str(exc))
