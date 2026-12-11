import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="FHS Health Data Dashboard",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🩺 Framingham Health Study Dashboard")
st.caption(
    "An interactive exploration of participant characteristics, cardiovascular "
    "outcomes and selected risk factors."
)

# -----------------------------
# Data loading and preparation
# -----------------------------
@st.cache_data
def load_data(file_bytes=None):
    """Load the repository CSV, or uploaded CSV bytes."""
    if file_bytes is not None:
        from io import BytesIO
        data = pd.read_csv(BytesIO(file_bytes))
    else:
        data = pd.read_csv("fhs.csv")

    # Remove accidental spaces in column names and text values.
    data.columns = data.columns.astype(str).str.strip()
    for col in data.select_dtypes(include=["object"]).columns:
        data[col] = data[col].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )

    # Convert known numeric columns safely.
    for col in data.columns:
        if col.lower().startswith(("age", "totchol", "sysbp", "diabp", "cigpday",
                                   "bmi", "heartrte", "glucose", "hdlc", "ldlc",
                                   "time", "bmidiff")):
            data[col] = pd.to_numeric(data[col], errors="coerce")
    return data


with st.sidebar:
    st.header("Dashboard controls")
    uploaded_file = st.file_uploader(
        "Optional: upload a replacement FHS CSV",
        type=["csv"],
        help="If no file is uploaded, the app reads fhs.csv from the GitHub repository.",
    )

try:
    if uploaded_file is not None:
        df = load_data(uploaded_file.getvalue())
    else:
        df = load_data()
except FileNotFoundError:
    st.error(
        "The file 'fhs.csv' was not found. Add fhs.csv to the same GitHub "
        "repository folder as app.py, or upload it using the sidebar."
    )
    st.stop()
except Exception as exc:
    st.error(f"Could not read the dataset: {exc}")
    st.stop()

if df.empty:
    st.warning("The uploaded dataset contains no records.")
    st.stop()

# Main variables in this dataset
outcome_cols = {
    "Death": "death",
    "Cardiovascular disease": "cvd",
    "Coronary heart disease": "anychd",
    "Stroke": "stroke",
    "Angina": "angina",
    "Hospitalised myocardial infarction": "hospmi",
    "Myocardial infarction / fatal CHD": "mi_fchd",
    "Hypertension": "hyperten",
}
available_outcomes = {label: col for label, col in outcome_cols.items() if col in df.columns}

# -----------------------------
# Sidebar filters
# -----------------------------
filtered = df.copy()

with st.sidebar:
    st.subheader("Filter participants")

    if "sex1" in filtered.columns:
        sex_values = sorted(filtered["sex1"].dropna().astype(str).unique().tolist())
        selected_sexes = st.multiselect("Sex", sex_values, default=sex_values)
        if selected_sexes:
            filtered = filtered[filtered["sex1"].astype(str).isin(selected_sexes)]

    if "age1" in filtered.columns and filtered["age1"].notna().any():
        min_age = int(filtered["age1"].min())
        max_age = int(filtered["age1"].max())
        age_range = st.slider(
            "Age at first examination",
            min_value=min_age,
            max_value=max_age,
            value=(min_age, max_age),
        )
        filtered = filtered[
            filtered["age1"].between(age_range[0], age_range[1], inclusive="both")
        ]

    if "cursmoke1" in filtered.columns:
        smoke_values = sorted(filtered["cursmoke1"].dropna().astype(str).unique().tolist())
        selected_smoking = st.multiselect(
            "Current smoking status", smoke_values, default=smoke_values
        )
        if selected_smoking:
            filtered = filtered[filtered["cursmoke1"].astype(str).isin(selected_smoking)]

    if "diabetes1" in filtered.columns:
        diabetes_values = sorted(
            filtered["diabetes1"].dropna().astype(str).unique().tolist()
        )
        selected_diabetes = st.multiselect(
            "Diabetes status", diabetes_values, default=diabetes_values
        )
        if selected_diabetes:
            filtered = filtered[
                filtered["diabetes1"].astype(str).isin(selected_diabetes)
            ]

    st.divider()
    st.caption("Filters apply to all dashboard tabs.")

if filtered.empty:
    st.warning("No participants match the selected filters. Adjust the filters in the sidebar.")
    st.stop()

# -----------------------------
# Helper functions
# -----------------------------
def yes_count(series):
    return int(series.astype(str).str.lower().eq("yes").sum())

def yes_rate(series):
    valid = series.dropna()
    if len(valid) == 0:
        return 0.0
    return 100 * valid.astype(str).str.lower().eq("yes").mean()

def outcome_summary(data, mapping):
    rows = []
    for label, col in mapping.items():
        if col in data.columns:
            valid = data[col].dropna()
            count = yes_count(valid)
            rows.append({
                "Outcome": label,
                "Yes": count,
                "No": int(len(valid) - count),
                "Records": int(len(valid)),
                "Percentage Yes": round(100 * count / len(valid), 1) if len(valid) else 0,
            })
    return pd.DataFrame(rows)

# -----------------------------
# KPI row
# -----------------------------
st.subheader("Dashboard overview")
n = len(filtered)
kpi_cols = st.columns(5)

kpi_cols[0].metric("Participants", f"{n:,}")

for slot, label, col in [
    (1, "Deaths", "death"),
    (2, "CVD cases", "cvd"),
    (3, "CHD cases", "anychd"),
    (4, "Stroke cases", "stroke"),
]:
    if col in filtered.columns:
        count = yes_count(filtered[col])
        rate = yes_rate(filtered[col])
        kpi_cols[slot].metric(label, f"{count:,}", f"{rate:.1f}% of records")
    else:
        kpi_cols[slot].metric(label, "Not available")

st.caption(
    "Outcome percentages are calculated within the currently filtered records. "
    "They describe this dataset and should not be interpreted as population-wide estimates."
)

# -----------------------------
# Tabs
# -----------------------------
tab_overview, tab_outcomes, tab_risk, tab_visits, tab_data = st.tabs(
    ["Overview", "Health outcomes", "Risk factors", "Examination measures", "Data explorer"]
)

with tab_overview:
    left, right = st.columns(2)

    with left:
        if "age1" in filtered.columns:
            age_data = filtered.dropna(subset=["age1"])
            fig = px.histogram(
                age_data, x="age1", nbins=25,
                title="Age distribution at first examination",
                labels={"age1": "Age (years)", "count": "Number of participants"},
            )
            fig.update_layout(bargap=0.08)
            st.plotly_chart(fig, use_container_width=True)

    with right:
        if "sex1" in filtered.columns:
            sex_counts = (
                filtered["sex1"].fillna("Missing").astype(str)
                .value_counts().rename_axis("Sex").reset_index(name="Participants")
            )
            fig = px.pie(
                sex_counts, names="Sex", values="Participants",
                title="Participants by sex", hole=0.35
            )
            st.plotly_chart(fig, use_container_width=True)

    if available_outcomes:
        st.markdown("#### Selected health outcomes")
        summary = outcome_summary(filtered, {
            "Death": "death",
            "Cardiovascular disease": "cvd",
            "Coronary heart disease": "anychd",
            "Stroke": "stroke",
        })
        if not summary.empty:
            fig = px.bar(
                summary, x="Outcome", y="Percentage Yes",
                text="Percentage Yes",
                title="Percentage of records marked 'Yes' for selected outcomes",
                labels={"Percentage Yes": "Records marked Yes (%)"},
            )
            fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig.update_layout(yaxis_range=[0, min(100, max(10, summary["Percentage Yes"].max() * 1.2))])
            st.plotly_chart(fig, use_container_width=True)

with tab_outcomes:
    st.markdown("Explore the frequency of the health outcomes recorded in the dataset.")
    if available_outcomes:
        outcome_table = outcome_summary(filtered, available_outcomes)
        selected_outcome = st.selectbox(
            "Choose an outcome to examine",
            list(available_outcomes.keys()),
        )
        selected_col = available_outcomes[selected_outcome]
        valid = filtered[selected_col].dropna().astype(str)
        counts = valid.value_counts().reindex(["No", "Yes"], fill_value=0).reset_index()
        counts.columns = ["Response", "Participants"]

        c1, c2 = st.columns([1, 1])
        with c1:
            fig = px.bar(
                counts, x="Response", y="Participants", color="Response",
                title=f"{selected_outcome}: Yes / No",
                text="Participants",
            )
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            st.metric(f"{selected_outcome} records marked Yes", f"{yes_count(valid):,}")
            st.metric("Percentage marked Yes", f"{yes_rate(valid):.1f}%")

        st.markdown("#### Outcome summary")
        st.dataframe(outcome_table, use_container_width=True, hide_index=True)

        if "sex1" in filtered.columns:
            by_sex = (
                filtered.groupby("sex1", dropna=False)[selected_col]
                .apply(yes_rate).reset_index(name="Percentage Yes")
            )
            by_sex["sex1"] = by_sex["sex1"].fillna("Missing").astype(str)
            fig = px.bar(
                by_sex, x="sex1", y="Percentage Yes",
                title=f"{selected_outcome} by sex",
                labels={"sex1": "Sex", "Percentage Yes": "Records marked Yes (%)"},
                text="Percentage Yes",
            )
            fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No recognised outcome columns were found in this dataset.")

with tab_risk:
    st.markdown(
        "Compare selected risk-factor measurements and recorded outcomes. "
        "These are descriptive associations, not proof of cause and effect."
    )

    numeric_choices = [
        c for c in ["age1", "totchol1", "sysbp1", "diabp1", "bmi1",
                    "cigpday1", "heartrte1", "glucose1", "hdlc1", "ldlc1"]
        if c in filtered.columns and pd.api.types.is_numeric_dtype(filtered[c])
    ]

    if numeric_choices:
        chosen_measure = st.selectbox(
            "Select a measure", numeric_choices,
            format_func=lambda x: {
                "age1": "Age (years)",
                "totchol1": "Total cholesterol",
                "sysbp1": "Systolic blood pressure",
                "diabp1": "Diastolic blood pressure",
                "bmi1": "BMI",
                "cigpday1": "Cigarettes per day",
                "heartrte1": "Heart rate",
                "glucose1": "Glucose",
                "hdlc1": "HDL cholesterol",
                "ldlc1": "LDL cholesterol",
            }.get(x, x)
        )

        c1, c2 = st.columns(2)
        measure_data = filtered.dropna(subset=[chosen_measure])
        with c1:
            fig = px.histogram(
                measure_data, x=chosen_measure, nbins=30,
                title=f"Distribution of {chosen_measure}",
            )
            st.plotly_chart(fig, use_container_width=True)

        if "cvd" in filtered.columns:
            with c2:
                fig = px.box(
                    filtered.dropna(subset=[chosen_measure, "cvd"]),
                    x="cvd", y=chosen_measure, color="cvd",
                    title=f"{chosen_measure} by cardiovascular disease status",
                    labels={"cvd": "CVD recorded", chosen_measure: chosen_measure},
                )
                st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    if "cursmoke1" in filtered.columns and "cvd" in filtered.columns:
        with c1:
            smoke_cvd = (
                filtered.groupby("cursmoke1", dropna=False)["cvd"]
                .apply(yes_rate).reset_index(name="CVD percentage")
            )
            smoke_cvd["cursmoke1"] = smoke_cvd["cursmoke1"].fillna("Missing").astype(str)
            fig = px.bar(
                smoke_cvd, x="cursmoke1", y="CVD percentage",
                title="CVD percentage by smoking status",
                labels={"cursmoke1": "Current smoking status"},
                text="CVD percentage",
            )
            fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            st.plotly_chart(fig, use_container_width=True)

    if "diabetes1" in filtered.columns and "cvd" in filtered.columns:
        with c2:
            diabetes_cvd = (
                filtered.groupby("diabetes1", dropna=False)["cvd"]
                .apply(yes_rate).reset_index(name="CVD percentage")
            )
            diabetes_cvd["diabetes1"] = diabetes_cvd["diabetes1"].fillna("Missing").astype(str)
            fig = px.bar(
                diabetes_cvd, x="diabetes1", y="CVD percentage",
                title="CVD percentage by diabetes status",
                labels={"diabetes1": "Diabetes status"},
                text="CVD percentage",
            )
            fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            st.plotly_chart(fig, use_container_width=True)

with tab_visits:
    st.markdown(
        "The dataset has repeated measurement columns ending in 1, 2 and 3. "
        "This section compares available measurements across those examination records."
    )
    measure_options = {
        "Age": ["age1", "age2", "age3"],
        "BMI": ["bmi1", "bmi2", "bmi3"],
        "Systolic blood pressure": ["sysbp1", "sysbp2", "sysbp3"],
        "Diastolic blood pressure": ["diabp1", "diabp2", "diabp3"],
        "Total cholesterol": ["totchol1", "totchol2", "totchol3"],
        "Heart rate": ["heartrte1", "heartrte2", "heartrte3"],
        "Glucose": ["glucose1", "glucose2", "glucose3"],
    }
    available_measures = {
        label: cols for label, cols in measure_options.items()
        if any(c in filtered.columns for c in cols)
    }

    if available_measures:
        measure_label = st.selectbox("Choose a measure to compare", list(available_measures))
        rows = []
        for period, col in enumerate(available_measures[measure_label], start=1):
            if col in filtered.columns:
                values = pd.to_numeric(filtered[col], errors="coerce").dropna()
                if len(values):
                    rows.append({
                        "Examination": f"Period {period}",
                        "Available records": len(values),
                        "Mean": values.mean(),
                        "Median": values.median(),
                        "Minimum": values.min(),
                        "Maximum": values.max(),
                    })
        if rows:
            visit_summary = pd.DataFrame(rows)
            fig = px.line(
                visit_summary, x="Examination", y="Mean", markers=True,
                title=f"Mean {measure_label.lower()} across examination periods",
                hover_data=["Available records", "Median"],
            )
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(
                visit_summary.round(2), use_container_width=True, hide_index=True
            )
        else:
            st.info("No non-missing values were found for this measure.")
    else:
        st.info("No repeated examination measurements were found.")

with tab_data:
    st.markdown("#### Dataset information")
    c1, c2, c3 = st.columns(3)
    c1.metric("Rows in source data", f"{len(df):,}")
    c2.metric("Columns in source data", f"{df.shape[1]:,}")
    c3.metric("Rows after filters", f"{len(filtered):,}")

    st.markdown("#### Preview of filtered records")
    st.dataframe(filtered.head(100), use_container_width=True)

    st.markdown("#### Missing values by variable")
    missing = pd.DataFrame({
        "Variable": df.columns,
        "Missing values": df.isna().sum().values,
        "Missing (%)": (df.isna().mean().values * 100).round(2),
    }).sort_values("Missing (%)", ascending=False)
    st.dataframe(missing, use_container_width=True, hide_index=True)

    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered data as CSV",
        data=csv,
        file_name="fhs_filtered_data.csv",
        mime="text/csv",
    )

st.divider()
st.caption(
    "For educational and exploratory use only. Check the dataset documentation for "
    "variable definitions, units, sampling details and follow-up period before drawing "
    "scientific or clinical conclusions."
)
