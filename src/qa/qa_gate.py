from src.qa.discount_oracle import run_discount_oracle_tests

def evaluate_qa(validation: dict, parsed: dict | None, model_error: str | None = None) -> dict:
    issues = []
    syntax_status = "passed" if validation.get("valid") else "failed"

    if not validation.get("valid"):
        issues.extend({"type": "Syntax", "detail": e} for e in validation.get("errors", []))
    if model_error:
        issues.append({"type": "Logic", "detail": f"Model execution/parsing error: {model_error}"})
    if parsed is None and not model_error:
        issues.append({"type": "Logic", "detail": "No parsed model response."})

    if model_error or not validation.get("valid") or parsed is None:
        decision = "REJECT"
        logic_status = "not_evaluated"
    elif parsed.get("decision") == "REJECT":
        decision = "REJECT"
        logic_status = "review_required"
    else:
        # Schema validity is not proof of business correctness.
        # Until task-specific tests and human review are wired into this gate,
        # the safest outcome is FIX rather than automatic ACCEPT.
        decision = "FIX"
        logic_status = "review_required"

    return {
        "syntax": syntax_status,
        "logic": logic_status,
        "issues": issues,
        "decision": decision,
        "note": "MVP policy: valid JSON alone never earns ACCEPT. Task-specific tests and/or human approval are required."
    }

def discount_qa_report() -> dict:
    cases = run_discount_oracle_tests()
    return {"cases": cases, "passed": sum(x["passed"] for x in cases), "failed": sum(not x["passed"] for x in cases)}
