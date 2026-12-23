import os
import tempfile
from pathlib import Path
import sqlite3
from contextlib import closing

import matplotlib

# Render server-side without a GUI event loop across browser sessions.
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

CSV_FILE = Path(__file__).with_name("StudentPerformanceFactors.csv")
TEXT_MISSING = ["Teacher_Quality", "Parental_Education_Level", "Distance_from_Home"]
MAIN_CHOICES = ["Parental_Involvement", "Access_to_Resources", "Motivation_Level"]
EXTRA_NUMBERS = ["Previous_Scores", "Sleep_Hours", "Tutoring_Sessions", "Physical_Activity"]
EXTRA_CHOICES = ["Extracurricular_Activities", "Internet_Access", "Family_Income",
                 "Teacher_Quality", "School_Type", "Peer_Influence", "Learning_Disabilities",
                 "Parental_Education_Level", "Distance_from_Home"]
SCHEMA = """
CREATE TABLE IF NOT EXISTS student (
    Student_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Gender TEXT,
    Age INTEGER,
    Hours_Studied INTEGER,
    Attendance INTEGER,
    Exam_Score INTEGER,
    Previous_Scores INTEGER,
    Sleep_Hours INTEGER,
    Tutoring_Sessions INTEGER,
    Physical_Activity INTEGER,
    Parental_Involvement TEXT,
    Access_to_Resources TEXT,
    Motivation_Level TEXT,
    Extracurricular_Activities TEXT,
    Internet_Access TEXT,
    Family_Income TEXT,
    Teacher_Quality TEXT,
    School_Type TEXT,
    Peer_Influence TEXT,
    Learning_Disabilities TEXT,
    Parental_Education_Level TEXT,
    Distance_from_Home TEXT
)
"""

st.set_page_config(page_title="Student Performance System", layout="wide")
st.html("""
<style>
.stMainBlockContainer {padding-top:4.5rem;max-width:1240px;}
.student-head {padding:22px 26px;border-radius:18px;background:#172f49;color:#edf8ff;}
.student-head span {font:700 .74rem system-ui;letter-spacing:.13em;color:#9edfd6;}
.student-head h1 {font-size:clamp(1.85rem,4vw,2.6rem);letter-spacing:-.04em;color:white;padding:4px 0;}
[data-testid="stMetric"] {padding:14px 18px;border:1px solid #60859966;border-radius:14px;}
[data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;}
@media(max-width:550px){.stMainBlockContainer{padding:4rem 1rem 3rem;}.student-head{padding:16px;}}
.scope-note {font-size:.9rem;line-height:1.5;color:var(--st-text-color,inherit);}
.student-head{padding:14px 20px;display:flex;align-items:center;justify-content:space-between;gap:8px}
.student-head h1{font:650 clamp(1.35rem,3vw,2rem)/1.2 system-ui;margin:0!important;padding:0!important}
.student-head span{order:2;font-size:10px}
.cohort-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;}
.cohort-grid section{min-width:0;padding:14px;border-radius:12px;border:1px solid #c5d8df;color:#17394b;background:#f2f7fa;}
.cohort-grid section:first-child{background:#def3ec;}
.cohort-grid b,.cohort-grid small{display:block;font-size:13px}
.cohort-grid strong{font:650 clamp(18px,3vw,30px)/1.5 system-ui;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.cohort-grid small{color:#355369}
@media(max-width:580px){
.student-head span{display:none}.student-head{padding:13px}
.cohort-grid{gap:5px}.cohort-grid section{padding:9px 6px}
.cohort-grid b,.cohort-grid small{font-size:11px}
.stMainBlockContainer [data-testid="stVerticalBlock"]{gap:.5rem}
}
</style>
<header class="student-head"><span>ACADEMIC ANALYSIS</span><h1>Student performance</h1></header>
""")

if "student_storage" not in st.session_state:
    st.session_state.student_storage = tempfile.TemporaryDirectory(prefix="student-demo-")
DB_FILE = os.environ.get("STUDENT_DB_PATH") or str(Path(st.session_state.student_storage.name) / "student.db")
if os.environ.get("STUDENT_DB_PATH"):
    st.warning("Shared database enabled. All visitors can access and change these records.")


if not os.path.exists(CSV_FILE):
    st.error(f"Place '{CSV_FILE}' in the folder where you run this app.")
    st.stop()

raw = pd.read_csv(CSV_FILE)
clean = raw.copy()
for col in TEXT_MISSING:
    clean[col] = clean[col].fillna(clean[col].mode()[0])

df = clean.copy()
df["Study_Efficiency"] = (df["Exam_Score"] / df["Hours_Studied"].replace(0, np.nan)).round(2)
df["Performance_Category"] = np.select(
    [df["Exam_Score"] >= 80, df["Exam_Score"] >= 60],
    ["Excellent", "Good"],
    default="Needs Improvement")


def execute(query, params=()):
    with closing(sqlite3.connect(DB_FILE)) as con, con:
        return con.execute(query, params).lastrowid


def fetch(query, params=()):
    with closing(sqlite3.connect(DB_FILE)) as con:
        return pd.read_sql_query(query, con, params=params)


def create_database():
    with closing(sqlite3.connect(DB_FILE, isolation_level=None)) as con:
        con.execute("BEGIN IMMEDIATE")
        try:
            con.execute(SCHEMA)
            imported = con.execute(
                "SELECT 1 FROM sqlite_sequence WHERE name = 'student'").fetchone()
            if not imported:
                columns = ", ".join(clean.columns)
                marks = ", ".join("?" * len(clean.columns))
                con.executemany(f"INSERT INTO student ({columns}) VALUES ({marks})",
                                clean.astype(object).values.tolist())
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise


def student_form(key, button, current):
    adding = not current

    def choice(area, col, blank):
        options = sorted(clean[col].unique().tolist())
        value = current.get(col)
        if value is not None and value not in options:
            options.append(value)
        if value in options:
            index = options.index(value)
        else:
            index = None if blank or not adding else 0
        return area.selectbox(col.replace("_", " "), options, index=index)

    def number(area, label, col, low, high, default=None):
        value = current.get(col)
        if value is not None:
            value = int(value)
        elif adding:
            value = default
        return area.number_input(label, min_value=low, max_value=high, value=value, step=1)

    with st.form(key):
        left, right = st.columns(2)
        values = {
            "Gender": choice(left, "Gender", False),
            "Age": number(right, "Age (optional)", "Age", 0, 120),
            "Hours_Studied": number(left, "Hours studied", "Hours_Studied", 0, 168, 20),
            "Attendance": number(right, "Attendance (%)", "Attendance", 0, 100, 75),
            "Exam_Score": number(left, "Exam score", "Exam_Score", 0, 101, 60),
        }
        for col, area in zip(MAIN_CHOICES, [right, left, right]):
            values[col] = choice(area, col, False)

        with st.expander("Additional student details (optional)"):
            first, second = st.columns(2)
            for i, col in enumerate(EXTRA_NUMBERS):
                area = first if i % 2 == 0 else second
                values[col] = number(area, col.replace("_", " "), col, 0, None)
            for i, col in enumerate(EXTRA_CHOICES):
                area = first if i % 2 == 0 else second
                values[col] = choice(area, col, True)

        submitted = st.form_submit_button(button)
    return submitted, values


def show_chart(fig):
    fig.set_layout_engine("constrained")
    st.pyplot(fig)
    plt.close(fig)


create_database()

module = st.sidebar.radio("Module", ["Data Analysis", "Visualization", "Database Management"], index=1)

if module == "Database Management":
    if not os.environ.get("STUDENT_DB_PATH"):
        st.html('<div class="scope-note">Session only · Changes expire when you leave. Use sample data only.</div>')
    st.info("This practice database starts with a copy of the sample CSV. Edits only affect SQLite. The analysis and charts keep using the original CSV.")
else:
    st.html('<div class="scope-note">Original CSV · SQLite edits do not change these charts.</div>')

if module == "Data Analysis":
    st.subheader("First 10 records")
    st.dataframe(raw.head(10))

    st.subheader("Dataset information")
    a, b, c = st.columns(3)
    a.metric("Student records", len(raw))
    b.metric("Columns", len(raw.columns))
    c.metric("Memory usage", f"{raw.memory_usage(deep=True).sum() / 1024 ** 2:.2f} MB")
    info = pd.DataFrame({
        "Column": raw.columns,
        "Data type": raw.dtypes.astype(str).values,
        "Non-empty records": raw.count().values})
    st.dataframe(info, hide_index=True)

    st.subheader("Missing values")
    st.dataframe(pd.DataFrame({"Before": raw.isnull().sum(), "After": clean.isnull().sum()}))
    st.caption("Missing text values are filled with the most frequent value of each column.")

    st.subheader("NumPy statistics")
    score = df["Exam_Score"].to_numpy()
    hours = df["Hours_Studied"].to_numpy()
    a, b, c = st.columns(3)
    a.metric("Mean score", f"{np.mean(score):.2f}")
    b.metric("Median score", f"{np.median(score):.2f}")
    c.metric("Standard deviation", f"{np.std(score):.2f}")
    a.metric("Minimum hours studied", int(np.min(hours)))
    b.metric("Maximum hours studied", int(np.max(hours)))
    c.metric("Students scoring above 80", int(np.sum(score > 80)))

    st.subheader("New columns")
    st.dataframe(df[["Hours_Studied", "Exam_Score", "Study_Efficiency",
                     "Performance_Category"]].head(10))
    st.caption("Excellent: 80 and above. Good: 60 to below 80. Needs Improvement: below 60.")

elif module == "Visualization":

    st.sidebar.header("Filters")
    filtered = df
    for col in ["Gender"] + MAIN_CHOICES:
        choices = sorted(df[col].unique().tolist())
        picked = st.sidebar.multiselect(col.replace("_", " "), choices, default=choices)
        filtered = filtered[filtered[col].isin(picked)]

    if filtered.empty:
        st.warning("No students match these filters. Select at least one value in each filter.")
        st.stop()

    st.markdown(f"**{len(filtered):,} of {len(df):,} students** · Change filters in the sidebar")
    cards = []
    for label, col, suffix, unit in [("Exam score", "Exam_Score", "", "pts"),
                                     ("Attendance", "Attendance", "%", "pp"),
                                     ("Study hours", "Hours_Studied", "", "h")]:
        mean, overall = filtered[col].mean(), df[col].mean()
        delta = round(mean - overall, 2)
        comparison = f"{delta:+.2f} {unit}" if delta else "Same mean"
        cards.append(f"<section><b>{label}</b><strong>{mean:.2f}{suffix}</strong>"
                     f"<small>All {overall:.2f}{suffix}</small><small>{comparison}</small></section>")
    st.html('<div class="cohort-grid">' + "".join(cards) + '</div>')
    chart = st.radio("Measure", ["Scores", "Study time", "Attendance", "Performance bands"],
                     horizontal=True, label_visibility="collapsed")
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    if chart == "Scores":
        bins = np.linspace(df.Exam_Score.min(), df.Exam_Score.max() + 1, 19)
        ax.hist(filtered.Exam_Score, bins=bins, color="#196f72", edgecolor="white")
        if len(filtered) < len(df):
            ax.axvline(df.Exam_Score.mean(), color="#842b4d", ls="--", lw=2, label="Full sample mean")
        ax.axvline(filtered.Exam_Score.mean(), color="#172f49", lw=2, label="Selection mean")
        ax.legend(frameon=False)
        ax.set(xlabel="Exam score (points)", ylabel="Students")
    elif chart == "Performance bands":
        counts = filtered.Performance_Category.value_counts()
        bars = ax.barh(counts.index, counts, color="#215886")
        ax.bar_label(bars, padding=4)
        ax.set_xlim(0, max(counts) * 1.2)
        ax.set_xlabel("Students")
    else:
        field, label = ("Hours_Studied", "Study time (hours)") if chart == "Study time" else ("Attendance", "Attendance (%)")
        ax.scatter(filtered[field], filtered.Exam_Score, color="#226284", alpha=.38, s=22, edgecolors="none")
        ax.set(xlabel=label, ylabel="Exam score (points)")
    ax.spines[["right", "top"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=.18)
    ax.tick_params(labelsize=12)
    ax.xaxis.label.set_size(13)
    ax.yaxis.label.set_size(13)
    show_chart(fig)
    st.html('<div class="scope-note">Differences compare averages with all students. Attendance uses percentage points (pp).</div>')
    with st.expander("Compare and download group statistics"):
        group = st.selectbox("Group the selection by", ["Gender"] + MAIN_CHOICES,
                             format_func=lambda name: name.replace("_", " "))
        summary = filtered.groupby(group, observed=True).agg(
            Students=("Exam_Score", "size"), Mean_score=("Exam_Score", "mean"),
            Median_score=("Exam_Score", "median"), Attendance_pct=("Attendance", "mean"),
            Study_hours=("Hours_Studied", "mean")).round(2).reset_index()
        st.dataframe(summary, hide_index=True)
        st.download_button("Download group summary", summary.to_csv(index=False).encode("utf-8-sig"),
                           file_name="student-groups.csv", mime="text/csv")
    with st.expander("View chart data as a table"):
        st.dataframe(filtered[["Exam_Score", "Hours_Studied", "Attendance", "Performance_Category"]],
                     hide_index=True, width="stretch")

    st.download_button("Download filtered records",
                       filtered.to_csv(index=False),
                       "filtered_students.csv",
                       "text/csv")

else:
    if "message" in st.session_state:
        st.success(st.session_state.pop("message"))

    action = st.radio("Operation", ["Add", "View", "Update", "Delete", "Search"], horizontal=True)

    if action == "Add":
        submitted, values = student_form("add", "Add student", {})
        if submitted:
            columns = ", ".join(values)
            marks = ", ".join("?" * len(values))
            new_id = execute(f"INSERT INTO student ({columns}) VALUES ({marks})",
                             list(values.values()))
            st.session_state["message"] = f"Student added with ID {new_id}."
            st.rerun()

    elif action == "View":
        total = int(fetch("SELECT COUNT(*) AS n FROM student")["n"][0])
        st.write(f"Total records: {total}")

    else:
        sid = int(st.number_input("Student ID", min_value=1, step=1))
        record = fetch("SELECT * FROM student WHERE Student_ID = ?", (sid,))
        if record.empty:
            st.warning("No student found with this ID.")
        elif action == "Update":
            current = record.astype(object).where(record.notna(), None).to_dict("records")[0]
            submitted, values = student_form(f"update_{sid}", "Save changes", current)
            if submitted:
                changes = ", ".join(f"{col} = ?" for col in values)
                execute(f"UPDATE student SET {changes} WHERE Student_ID = ?",
                        list(values.values()) + [sid])
                st.session_state["message"] = f"Student {sid} updated."
                st.rerun()
        else:
            st.dataframe(record, hide_index=True)
            if action == "Delete" and st.button("Delete this student"):
                execute("DELETE FROM student WHERE Student_ID = ?", (sid,))
                st.session_state["message"] = f"Student {sid} deleted."
                st.rerun()

    st.subheader("Student records in SQLite")
    st.dataframe(fetch("SELECT * FROM student ORDER BY Student_ID DESC"), hide_index=True)
