
import time
from typing import Any

from config.model_config import (
    get_gemini_config,
    get_groq_config,
)

from src.graph.state import (
    ModelProvider,
    ModelResult,
    PipelineState,
)

from src.runner.gemini import run_gemini
from src.runner.groq import run_groq


# ==========================================
# MODEL CONFIGURATION
# ==========================================

SUPPORTED_MODELS: tuple[ModelProvider, ...] = (
    "gemini",
    "groq",
)


# ==========================================
# MODEL HELPERS
# ==========================================

def _get_model_name(provider: ModelProvider) -> str:
    """
    Return the configured model name for a provider.
    """
    if provider == "gemini":
        return get_gemini_config().model_name

    if provider == "groq":
        return get_groq_config().model_name

    raise ValueError(f"Unsupported model provider: {provider}")


def _execute_model(
    provider: ModelProvider,
    prompt: str,
) -> ModelResult:
    """
    Execute a single model and collect its result.

    Model execution errors are captured in ModelResult
    instead of stopping the entire orchestration process.
    """
    model_name = _get_model_name(provider)
    start_time = time.perf_counter()

    try:
        if provider == "gemini":
            raw_response = run_gemini(prompt)

        elif provider == "groq":
            raw_response = run_groq(prompt)

        else:
            raise ValueError(
                f"Unsupported model provider: {provider}"
            )

        execution_time = time.perf_counter() - start_time

        return {
            "provider": provider,
            "model_name": model_name,
            "raw_response": raw_response,
            "execution_time": round(execution_time, 3),
        }

    except Exception as exc:
        execution_time = time.perf_counter() - start_time

        return {
            "provider": provider,
            "model_name": model_name,
            "execution_time": round(execution_time, 3),
            "error": str(exc),
        }


# ==========================================
# MODEL VALIDATION
# ==========================================

def _validate_selected_models(
    selected_models: list[str],
) -> list[ModelProvider]:
    """
    Validate and normalize the selected model providers.
    """
    if not isinstance(selected_models, list) or not selected_models:
        raise ValueError(
            "At least one model must be selected."
        )

    validated_models: list[ModelProvider] = []

    for provider in selected_models:
        if provider not in SUPPORTED_MODELS:
            raise ValueError(
                f"Unsupported model provider: {provider}"
            )

        if provider in validated_models:
            continue

        validated_models.append(provider)

    return validated_models


# ==========================================
# MAIN MODEL RUNNER
# ==========================================

def run_selected_models(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Execute the selected LLM providers using the final prompt.

    Responsibilities:
        - Read the final prompt from PipelineState.
        - Read and validate the selected model providers.
        - Execute each selected model.
        - Measure individual model execution times.
        - Capture model execution errors independently.
        - Return model results as a partial State update.

    This function does not:
        - Build or modify prompts.
        - Validate the model's JSON response.
        - Compare model response quality.
        - Perform QA/QC.
        - Make the final Accept/Fix/Reject decision.

    Args:
        state: Current pipeline state.

    Returns:
        Partial PipelineState containing model_results.

    Raises:
        ValueError: If the prompt or selected models are invalid.
    """
    # --------------------------------------
    # 1. VALIDATE FINAL PROMPT
    # --------------------------------------

    prompt = state.get("final_prompt")

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError(
            "Final prompt is missing or empty."
        )

    # --------------------------------------
    # 2. VALIDATE SELECTED MODELS
    # --------------------------------------

    selected_models = state.get("selected_models")

    if selected_models is None:
        raise ValueError(
            "Selected models are not configured in PipelineState."
        )

    providers = _validate_selected_models(selected_models)

    # --------------------------------------
    # 3. EXECUTE SELECTED MODELS
    # --------------------------------------

    model_results: list[ModelResult] = []

    for provider in providers:
        result = _execute_model(
            provider=provider,
            prompt=prompt,
        )

        model_results.append(result)

    # --------------------------------------
    # 4. RETURN PARTIAL STATE UPDATE
    # --------------------------------------

    return {
        "model_results": model_results,
    }
