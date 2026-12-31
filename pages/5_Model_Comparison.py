
import pandas as pd
import plotly.express as px
import streamlit as st


st.title("⚖️ Model Comparison")
st.caption("Compare Gemini and Groq model execution results")

st.divider()


# ============================================================
# LOAD MODEL RESULTS
# ============================================================

result = st.session_state.get(
    "last_pipeline_result"
)

if not result:
    st.info(
        "No pipeline result available. "
        "Run a request in Coding Assistant first."
    )
    st.stop()


model_results = result.get(
    "model_results",
    [],
)

validated_responses = result.get(
    "validated_responses",
    {},
)

if not model_results:
    st.warning("No model execution results found.")
    st.stop()


# ============================================================
# MODEL EXECUTION TABLE
# ============================================================

st.subheader("Execution Overview")

comparison_data = []

for model in model_results:
    provider = model.get("provider", "unknown")

    response = validated_responses.get(
        provider,
        {},
    )

    comparison_data.append(
        {
            "Provider": provider,
            "Model": model.get("model_name", "N/A"),
            "Execution Time (s)": model.get(
                "execution_time",
                0,
            ),
            "Status": (
                "Failed"
                if model.get("error")
                else (
                    "Validated"
                    if response
                    else "Executed"
                )
            ),
            "Confidence": response.get(
                "confidence",
                "N/A",
            ),
            "Selected": (
                provider == result.get("selected_model")
            ),
        }
    )


df = pd.DataFrame(comparison_data)

st.dataframe(
    df,
    use_container_width=True,
    hide_index=True,
)


# ============================================================
# EXECUTION TIME CHART
# ============================================================

st.divider()
st.subheader("Execution Time Comparison")

successful_models = df[
    df["Status"] != "Failed"
]

if not successful_models.empty:
    fig = px.bar(
        successful_models,
        x="Provider",
        y="Execution Time (s)",
        color="Provider",
        text_auto=".3f",
        title="Model Execution Time",
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )
else:
    st.info("No successful model execution available.")


# ============================================================
# RESPONSE COMPARISON
# ============================================================

st.divider()
st.subheader("Response Comparison")

available_providers = list(
    validated_responses.keys()
)

if available_providers:
    columns = st.columns(
        len(available_providers)
    )

    for column, provider in zip(
        columns,
        available_providers,
    ):
        response = validated_responses[provider]

        with column:
            st.markdown(f"### {provider.upper()}")

            if provider == result.get("selected_model"):
                st.success("Selected by pipeline")

            st.write(
                "**Confidence:**",
                response.get("confidence", "N/A"),
            )

            st.write(
                "**Summary:**",
                response.get("summary", "N/A"),
            )

            st.write(
                "**Issue count:**",
                len(response.get("issues", [])),
            )

            with st.expander("View generated code"):
                st.code(
                    response.get("code", ""),
                    language=result.get(
                        "programming_language",
                        "text",
                    ),
                )

            with st.expander("View issues"):
                st.json(
                    response.get("issues", [])
                )
else:
    st.warning(
        "No valid model responses are available for comparison."
    )


# ============================================================
# MODEL ERRORS
# ============================================================

st.divider()
st.subheader("Model Execution Errors")

errors_found = False

for model in model_results:
    if model.get("error"):
        errors_found = True

        with st.expander(
            f"{model.get('provider', 'unknown')} error"
        ):
            st.error(model["error"])

if not errors_found:
    st.success("No model execution errors recorded.")


# ============================================================
# FINAL SELECTION
# ============================================================

st.divider()

st.subheader("Pipeline Model Selection")

st.metric(
    "Selected Model",
    result.get("selected_model") or "N/A",
)

st.write(
    "**Selection strategy:**",
    (
        result.get("comparison_result", {})
        .get("selection_strategy", "N/A")
    ),
)

st.caption(
    "Execution time and response metadata are descriptive metrics. "
    "They do not independently establish which model produces "
    "the most accurate or secure code."
)
