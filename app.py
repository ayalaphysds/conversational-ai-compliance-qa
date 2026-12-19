"""Interactive Morning Bot-Health, Compliance Audit & Vendor QA Calibration Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from conversational_qa.auditor import audit_dataset
from conversational_qa.calibration import build_calibration_summary
from conversational_qa.dataset import generate_synthetic_dataset
from conversational_qa.excel_report import excel_report_bytes

st.set_page_config(
    page_title="Conversational AI Compliance QA & Vendor Calibration",
    page_icon="🛡️",
    layout="wide",
)

st.title("Conversational AI Compliance QA & Vendor Calibration Workbench")
st.caption(
    "100% synthetic bilingual (EN/ES) voice & chat audit pipeline: morning bot-health alerts, "
    "7-SOP compliance verification, vendor QA dispute calibration, and automated Excel reporting."
)

with st.sidebar:
    st.header("Audit Configuration")
    n_records = st.slider("Synthetic transcripts", min_value=40, max_value=140, value=80, step=10)
    seed = st.number_input("Random seed", min_value=1, max_value=9999, value=42, step=1)
    channel_filter = st.multiselect("Channel", ["voice", "chat"], default=["voice", "chat"])
    lang_filter = st.multiselect("Language", ["en", "es"], default=["en", "es"])
    verdict_filter = st.multiselect(
        "Secondary Audit Verdict", ["PASS", "FAIL"], default=["PASS", "FAIL"]
    )

records = generate_synthetic_dataset(n_records=int(n_records), seed=int(seed))
results = audit_dataset(records)
summary = build_calibration_summary(results)

rec_by_id = {r.conversation_id: r for r in records}

# ── Top Executive KPIs ───────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Audited Transcripts", summary.total_audited)
c2.metric("Secondary Pass Rate", f"{summary.secondary_pass_rate_pct:.1f}%")
c3.metric("Vendor Reported Pass", f"{summary.vendor_pass_rate_pct:.1f}%")
c4.metric("Cohen's Kappa (Vendor)", f"{summary.cohens_kappa:.3f}")
c5.metric("P0 False-Pass Leaks", summary.critical_false_pass_leaks)

xlsx_data = excel_report_bytes(results, summary)
st.download_button(
    label="Download Executive QA & Vendor Calibration Workbook (.xlsx)",
    data=xlsx_data,
    file_name="conversational_ai_qa_report.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

# ── Daily Bot Health & Anomaly Alerts ────────────────────────────────────────
st.subheader("1. Morning Bot-Health Monitor & Anomaly Detection")
dh_df = pd.DataFrame([vars(d) for d in summary.daily_health])
fig_health = go.Figure()
fig_health.add_trace(
    go.Scatter(
        x=dh_df["date_str"],
        y=dh_df["pass_rate_pct"],
        mode="lines+markers",
        name="Pass Rate (%)",
        line={"color": "#1B365D", "width": 3},
    )
)
fig_health.add_trace(
    go.Bar(
        x=dh_df["date_str"],
        y=dh_df["silent_call_rate_pct"],
        name="Silent Call Rate (%)",
        marker_color="#DC2626",
        opacity=0.65,
    )
)
fig_health.update_layout(
    yaxis_title="Percentage (%)",
    xaxis_title="Date",
    barmode="overlay",
    height=330,
    margin={"l": 20, "r": 20, "t": 25, "b": 20},
)
st.plotly_chart(fig_health, use_container_width=True)

alerts_df = dh_df[dh_df["alert_flag"].str.startswith("ALERT")]
if not alerts_df.empty:
    st.warning(
        f"Detected {len(alerts_df)} day(s) with quality or silent-call alerts "
        f"(latest: {alerts_df.iloc[-1]['date_str']} — {alerts_df.iloc[-1]['alert_flag']})."
    )

# ── Vendor QA Calibration & Disputes ─────────────────────────────────────────
st.subheader("2. Vendor QA Calibration & Dispute Log")
left, right = st.columns([1, 2])
with left:
    cm = summary.confusion_matrix
    cm_df = pd.DataFrame(
        [[cm["both_pass"], cm["vendor_false_fail"]], [cm["vendor_false_pass"], cm["both_fail"]]],
        index=["Audit: PASS", "Audit: FAIL"],
        columns=["Vendor: PASS", "Vendor: FAIL"],
    )
    fig_cm = px.imshow(
        cm_df,
        text_auto=True,
        color_continuous_scale="Blues",
        aspect="auto",
        title="Secondary Audit vs. Vendor QA",
    )
    fig_cm.update_layout(height=300, margin={"l": 10, "r": 10, "t": 40, "b": 10})
    st.plotly_chart(fig_cm, use_container_width=True)

with right:
    disp_df = pd.DataFrame([vars(d) for d in summary.disputes])
    if not disp_df.empty:
        st.dataframe(disp_df, use_container_width=True, height=300)
    else:
        st.success("Zero vendor QA disputes detected.")

# ── Transcript Inspector ─────────────────────────────────────────────────────
st.subheader("3. End-to-End Transcript Inspector")
filtered = [
    r
    for r in results
    if r.channel in channel_filter
    and r.language in lang_filter
    and r.secondary_verdict in verdict_filter
]
audit_df = pd.DataFrame(
    [
        {
            "Conversation ID": r.conversation_id,
            "Date": r.date_str,
            "Channel": r.channel,
            "Lang": r.language.upper(),
            "Bot": r.bot_version,
            "Audit": r.secondary_verdict,
            "Vendor": r.vendor_verdict,
            "Severity": r.highest_severity,
            "Findings": r.audit_summary,
        }
        for r in filtered
    ]
)
st.dataframe(audit_df, use_container_width=True, height=260)

if filtered:
    selected_id = st.selectbox("Inspect transcript details:", [r.conversation_id for r in filtered])
    sel_rec = rec_by_id[selected_id]
    sel_res = next(r for r in filtered if r.conversation_id == selected_id)
    st.markdown(
        f"**{selected_id}** · `{sel_rec.channel}` · `{sel_rec.language.upper()}` · "
        f"Audit: **{sel_res.secondary_verdict}** · Vendor: **{sel_res.vendor_verdict}**"
    )
    for t in sel_rec.turns:
        sil_tag = f" *(silence: {t.silence_seconds:.1f}s)*" if t.silence_seconds >= 2.0 else ""
        st.markdown(f"- **{t.speaker.upper()}:** {t.text or '[SILENCE / EMPTY RESPONSE]'}{sil_tag}")
    if sel_res.violations:
        st.error(f"Violations: {sel_res.audit_summary}")
