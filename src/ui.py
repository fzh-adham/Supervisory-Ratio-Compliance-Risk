import io
from dataclasses import asdict

import pandas as pd
import streamlit as st

from src.config import APP_TITLE
from src.evaluator import evaluate_rules, summarize_results
from src.models import Rule
from src.narrative import generate_narrative
from src.parsers import read_ratio_file, read_uploaded_text
from src.rule_extractor import extract_rules_with_llm
from src.text_utils import normalize_name


def render_rule_editor(rules: list[Rule]) -> list[Rule]:
    if not rules:
        return []

    rule_df = pd.DataFrame([asdict(rule) for rule in rules])
    edited = st.data_editor(
        rule_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "operator": st.column_config.SelectboxColumn("operator", options=[">=", "<=", "=="]),
            "severity": st.column_config.SelectboxColumn("severity", options=["High", "Medium", "Low"]),
        },
    )

    cleaned_rules: list[Rule] = []
    for _, row in edited.iterrows():
        try:
            cleaned_rules.append(
                Rule(
                    ratio=str(row["ratio"]),
                    operator=str(row["operator"]),
                    threshold=float(row["threshold"]),
                    severity=str(row["severity"]),
                    source_text=str(row["source_text"]),
                )
            )
        except Exception:
            continue

    return cleaned_rules


def export_assessment(summary: dict, rules: list[Rule], results: pd.DataFrame) -> bytes:
    export = io.BytesIO()
    with pd.ExcelWriter(export, engine="openpyxl") as writer:
        pd.DataFrame([summary]).to_excel(writer, index=False, sheet_name="Summary")
        pd.DataFrame([asdict(rule) for rule in rules]).to_excel(writer, index=False, sheet_name="Rules")
        results.to_excel(writer, index=False, sheet_name="Risk Results")
    return export.getvalue()


def render_app() -> None:
    st.title(APP_TITLE)
    st.caption(
        "Upload a guideline or standard file and a supervisory ratio time-series file to assess rule breaches and compliance risk."
    )

    guideline_file = st.file_uploader("Guideline or standard file", type=["txt", "md", "pdf"])
    ratio_file = st.file_uploader("Supervisory ratio time-series file", type=["xlsx", "xls", "csv"])

    if not guideline_file or not ratio_file:
        st.info("Upload both files to run the compliance assessment.")
        st.stop()

    guideline_text = read_uploaded_text(guideline_file)
    ratio_df = read_ratio_file(ratio_file)
    ratio_df.columns = [str(column).strip() for column in ratio_df.columns]

    date_like = {"date", "period", "month", "report date", "تاریخ", "دوره", "ماه", "سال", "زمان"}
    ratio_columns = [column for column in ratio_df.columns if normalize_name(column) not in date_like]

    left, right = st.columns([1, 1])

    with left:
        st.subheader("Uploaded Ratios")
        st.dataframe(ratio_df, use_container_width=True)

    with right:
        st.subheader("Guideline Text Preview")
        st.text_area("Extracted text", guideline_text[:5000], height=260, label_visibility="collapsed")

    extracted_rules, extraction_status = extract_rules_with_llm(guideline_text, ratio_columns)

    st.subheader("Extracted Rules")
    st.caption(extraction_status)

    if not extracted_rules:
        st.warning("No rules were extracted. Make sure the guideline includes ratio names, a threshold, and compliance wording.")
        st.stop()

    rules = render_rule_editor(extracted_rules)
    results = evaluate_rules(ratio_df, rules)
    summary = summarize_results(results)

    metric_cols = st.columns(4)
    metric_cols[0].metric("Overall Risk", summary["overall_risk"])
    metric_cols[1].metric("Max Risk Score", f"{summary['risk_score']}/100")
    metric_cols[2].metric("Breaches", summary["breaches"])
    metric_cols[3].metric("Observations", summary["observations"])

    st.subheader("Compliance Risk Narrative")
    st.markdown(generate_narrative(summary, rules, results))

    st.subheader("Risk by Observation")
    if results.empty:
        st.warning("Rules were extracted, but no observations could be evaluated against the uploaded ratio file.")
        st.stop()

    st.dataframe(
        results.sort_values(["Risk Score", "Date"], ascending=[False, True]),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Trend View")
    selected_ratio = st.selectbox("Ratio", sorted(results["Ratio"].unique()))
    chart_df = results[results["Ratio"] == selected_ratio].copy()
    st.line_chart(chart_df, x="Date", y=["Value", "Risk Score"], use_container_width=True)

    st.download_button(
        "Download compliance assessment",
        data=export_assessment(summary, rules, results),
        file_name="compliance_risk_assessment.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
