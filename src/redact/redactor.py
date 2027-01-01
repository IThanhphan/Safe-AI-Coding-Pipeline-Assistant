
from functools import lru_cache
from typing import Any

from presidio_analyzer import (
    AnalyzerEngine,
    Pattern,
    PatternRecognizer,
)
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

from src.graph.state import PipelineState


# ============================================================
# REDACTION CONFIGURATION
# ============================================================

DEFAULT_LANGUAGE = "en"

DEFAULT_SCORE_THRESHOLD = 0.4

# Entity types that should be detected and redacted.
SUPPORTED_ENTITIES = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "CREDIT_CARD",
    "IBAN_CODE",
    "IP_ADDRESS",
    "URL",
    "LOCATION",
    "DATE_TIME",
    "API_KEY",
]

# Mapping between redaction placeholders and entity types.
REDACTION_PLACEHOLDERS = {
    "PERSON": "[REDACTED_PERSON]",
    "EMAIL_ADDRESS": "[REDACTED_EMAIL]",
    "PHONE_NUMBER": "[REDACTED_PHONE]",
    "CREDIT_CARD": "[REDACTED_CREDIT_CARD]",
    "IBAN_CODE": "[REDACTED_IBAN]",
    "IP_ADDRESS": "[REDACTED_IP_ADDRESS]",
    "URL": "[REDACTED_URL]",
    "LOCATION": "[REDACTED_LOCATION]",
    "DATE_TIME": "[REDACTED_DATE_TIME]",
    "API_KEY": "[REDACTED_API_KEY]",
}


# ============================================================
# CUSTOM RECOGNIZER CONFIGURATION
# ============================================================

def _create_vietnamese_phone_recognizer() -> PatternRecognizer:
    """Create recognizer for Vietnamese phone numbers."""

    patterns = [
        Pattern(
            name="vietnamese_mobile",
            regex=r"(?<!\d)(?:\+84|0084|0)(?:3|5|7|8|9)\d{8}(?!\d)",
            score=0.85,
        ),
        Pattern(
            name="vietnamese_landline",
            regex=r"(?<!\d)(?:\+84|0084|0)(?:2\d{1,2})\d{7,8}(?!\d)",
            score=0.75,
        ),
    ]

    return PatternRecognizer(
        supported_entity="PHONE_NUMBER",
        patterns=patterns,
        context=[
            "phone",
            "mobile",
            "telephone",
            "contact",
            "sđt",
            "điện thoại",
            "số điện thoại",
        ],
    )


def _create_api_key_recognizer() -> PatternRecognizer:
    """Create recognizer for common API keys and access tokens."""

    patterns = [
        Pattern(
            name="openai_api_key",
            regex=r"\bsk-[A-Za-z0-9_-]{20,}\b",
            score=0.95,
        ),
        Pattern(
            name="github_personal_access_token",
            regex=r"\bgh[pousr]_[A-Za-z0-9_]{30,}\b",
            score=0.95,
        ),
        Pattern(
            name="google_api_key",
            regex=r"\bAIza[A-Za-z0-9_-]{30,}\b",
            score=0.95,
        ),
        Pattern(
            name="generic_api_key",
            regex=r"(?i)\b(?:api[_-]?key|access[_-]?token|secret[_-]?key)\s*[:=]\s*['\"]?([A-Za-z0-9_./+=-]{16,})",
            score=0.85,
        ),
    ]

    return PatternRecognizer(
        supported_entity="API_KEY",
        patterns=patterns,
        context=[
            "api",
            "api key",
            "secret",
            "token",
            "access token",
            "credential",
        ],
    )


# ============================================================
# ENGINE INITIALIZATION
# ============================================================

@lru_cache(maxsize=1)
def _get_analyzer_engine() -> AnalyzerEngine:
    """
    Initialize and cache Presidio AnalyzerEngine.

    Uses en_core_web_sm to reduce memory footprint and
    avoid permission/OOM errors on Streamlit Cloud.
    """
    configuration = {
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
    }

    provider = NlpEngineProvider(nlp_configuration=configuration)
    nlp_engine = provider.create_engine()

    analyzer = AnalyzerEngine(nlp_engine=nlp_engine)

    analyzer.registry.add_recognizer(
        _create_vietnamese_phone_recognizer()
    )

    analyzer.registry.add_recognizer(
        _create_api_key_recognizer()
    )

    return analyzer


@lru_cache(maxsize=1)
def _get_anonymizer_engine() -> AnonymizerEngine:
    """Initialize and cache Presidio AnonymizerEngine."""

    return AnonymizerEngine()


# ============================================================
# DETECTION HELPERS
# ============================================================

def _detect_sensitive_data(
    text: str,
    language: str = DEFAULT_LANGUAGE,
) -> list:
    """
    Detect sensitive entities in the input text.

    Returns analyzer results containing entity type,
    character positions and confidence scores.
    """

    analyzer = _get_analyzer_engine()

    results = analyzer.analyze(
        text=text,
        language=language,
        entities=SUPPORTED_ENTITIES,
        score_threshold=DEFAULT_SCORE_THRESHOLD,
    )

    return results


def _extract_sensitive_types(results: list) -> list[str]:
    """Extract unique sensitive entity types."""

    return sorted({
        result.entity_type
        for result in results
    })


# ============================================================
# ANONYMIZATION HELPERS
# ============================================================

def _build_anonymization_operators(
    entity_types: list[str],
) -> dict[str, OperatorConfig]:
    """
    Build replacement operators for detected entity types.

    Each entity type is replaced with its corresponding
    redaction placeholder.
    """

    operators = {}

    for entity_type in entity_types:

        placeholder = REDACTION_PLACEHOLDERS.get(
            entity_type,
            "[REDACTED]",
        )

        operators[entity_type] = OperatorConfig(
            "replace",
            {
                "new_value": placeholder,
            },
        )

    return operators


def _anonymize_sensitive_data(
    text: str,
    results: list,
) -> tuple[str, dict[str, str]]:
    """
    Replace detected sensitive information with placeholders.

    Returns:
        A tuple containing:
            - Anonymized text.
            - Mapping between placeholders and entity types.

    Original sensitive values are not stored in the mapping.
    """

    if not results:
        return text, {}

    anonymizer = _get_anonymizer_engine()

    entity_types = _extract_sensitive_types(results)

    operators = _build_anonymization_operators(
        entity_types
    )

    anonymized_result = anonymizer.anonymize(
        text=text,
        analyzer_results=results,
        operators=operators,
    )

    redaction_mapping = {
        REDACTION_PLACEHOLDERS.get(
            entity_type,
            "[REDACTED]",
        ): entity_type
        for entity_type in entity_types
    }

    return (
        anonymized_result.text,
        redaction_mapping,
    )


# ============================================================
# REDACTION VALIDATION
# ============================================================

def _validate_redaction_result(
    original_text: str,
    processed_text: str,
) -> bool:
    """
    Validate the anonymization result.

    Ensures that the processed text is a valid string
    and that the original input has not been returned
    as an invalid empty result.
    """

    if not isinstance(processed_text, str):
        return False

    if original_text and not processed_text:
        return False

    return True


# ============================================================
# MAIN REDACTION FUNCTION
# ============================================================

def redact_sensitive_data(
    state: PipelineState,
) -> dict[str, Any]:
    """
    Detect and redact sensitive information from user input.

    This function performs:
        1. Redaction configuration checking.
        2. Sensitive data detection using Presidio.
        3. Entity type extraction.
        4. Sensitive information anonymization.
        5. Redaction result validation.

    Returns partial updates for PipelineState.

    This module does not perform:
        - Input validation.
        - Dangerous content detection.
        - Prompt construction.
        - LLM execution.
        - QA/QC code analysis.
    """

    original_input = state.get("original_input")

    redaction_enabled = state.get(
        "redaction_enabled",
        True,
    )

    # --------------------------------------------------------
    # 1. Validate original input
    # --------------------------------------------------------

    if not isinstance(original_input, str):
        raise ValueError(
            "original_input must be a string before redaction."
        )

    # --------------------------------------------------------
    # 2. Check redaction configuration
    # --------------------------------------------------------

    if not redaction_enabled:

        return {
            "processed_input": original_input,
            "redaction_performed": False,
            "sensitive_data_detected": False,
            "sensitive_data_types": [],
            "redaction_mapping": {},
            "safety_passed": True,
            "safety_blocked": False,
            "safety_reason": "",

        }

    # --------------------------------------------------------
    # 3. Detect sensitive information
    # --------------------------------------------------------

    try:

        results = _detect_sensitive_data(
            text=original_input,
        )

        # ----------------------------------------------------
        # 4. Handle input without sensitive information
        # ----------------------------------------------------

        if not results:

            return {
                "processed_input": original_input,
                "redaction_performed": False,
                "sensitive_data_detected": False,
                "sensitive_data_types": [],
                "redaction_mapping": {},
                "safety_passed": True,
                "safety_blocked": False,
                "safety_reason": "",

            }

        # ----------------------------------------------------
        # 5. Extract sensitive entity types
        # ----------------------------------------------------

        sensitive_data_types = _extract_sensitive_types(
            results
        )

        # ----------------------------------------------------
        # 6. Anonymize sensitive information
        # ----------------------------------------------------

        processed_input, redaction_mapping = (
            _anonymize_sensitive_data(
                text=original_input,
                results=results,
            )
        )

        # ----------------------------------------------------
        # 7. Validate redaction result
        # ----------------------------------------------------

        if not _validate_redaction_result(
            original_text=original_input,
            processed_text=processed_input,
        ):
            raise ValueError(
                "Sensitive data redaction produced an invalid result."
            )

        # ----------------------------------------------------
        # 8. Build redaction result
        # ----------------------------------------------------

        return {
            "processed_input": processed_input,
            "redaction_performed": True,
            "sensitive_data_detected": True,
            "sensitive_data_types": sensitive_data_types,
            "redaction_mapping": redaction_mapping,
            "safety_passed": True,
            "safety_blocked": False,
            "safety_reason": "",
        }

    except Exception as exc:

        # Fail closed: do not return the original input
        # as processed data when redaction fails.

        raise RuntimeError(
            "Sensitive data detection or redaction failed."
        ) from exc
