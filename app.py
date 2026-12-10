import os
import sqlite3
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

# Page configuration
st.set_page_config(page_title="Student Performance Analytics and Management System", layout="wide")
st.title("Student Performance Analytics and Management System")

CSV_FILE = "StudentPerformanceFactors.csv"
XLSX_FILE = "StudentPerformanceFactors.xlsx"
DB_NAME = "student_performance.db"

VALID_GENDERS = ["Male", "Female"]
VALID_LEVELS = ["Low", "Medium", "High"]


# ---------------------------------------------------------
# Helper Functions: Validation
# ---------------------------------------------------------
def validate_student_data(gender, age, hours, attendance, score, parental, resources, motivation):
    errors = []

    if gender not in VALID_GENDERS:
        errors.append("Gender must be Male or Female.")
    if not (10 <= age <= 30):
        errors.append("Age must be between 10 and 30.")
    if not (0 <= hours <= 100):
        errors.append("Hours Studied must be between 0 and 100.")
    if not (0 <= attendance <= 100):
        errors.append("Attendance must be between 0 and 100.")
    if not (0 <= score <= 100):
        errors.append("Exam Score must be between 0 and 100.")
    if parental not in VALID_LEVELS:
        errors.append("Parental Involvement must be Low, Medium, or High.")
    if resources not in VALID_LEVELS:
        errors.append("Access to Resources must be Low, Medium, or High.")
    if motivation not in VALID_LEVELS:
        errors.append("Motivation Level must be Low, Medium, or High.")

    return errors


# ---------------------------------------------------------
# Helper Functions: Data Loading & Preprocessing
# ---------------------------------------------------------
def load_raw_data():
    if os.path.exists(CSV_FILE):
        return pd.read_csv(CSV_FILE)
    elif os.path.exists(XLSX_FILE):
        return pd.read_excel(XLSX_FILE)
    else:
        st.error(f"Dataset not found. Please place '{CSV_FILE}' in the project folder.")
        st.stop()


def preprocess_data(df):
    clean_df = df.copy()

    # Handle missing values: fill numeric columns with median, text/categorical columns with mode
    for col in clean_df.columns:
        if clean_df[col].isnull().sum() > 0:
            if pd.api.types.is_numeric_dtype(clean_df[col]):
                clean_df[col] = clean_df[col].fillna(clean_df[col].median())
            else:
                clean_df[col] = clean_df[col].fillna(clean_df[col].mode()[0])

    # New Column 1: Study_Efficiency = Exam_Score / Hours_Studied (safe from division by zero)
    clean_df["Study_Efficiency"] = np.where(
        clean_df["Hours_Studied"] > 0,
        (clean_df["Exam_Score"] / clean_df["Hours_Studied"]).round(2),
        0.0
    )

    # New Column 2: Performance_Category
    def categorize(score):
        if score >= 80:
            return "Excellent"
        elif score >= 60:
            return "Good"
        else:
            return "Needs Improvement"

    clean_df["Performance_Category"] = clean_df["Exam_Score"].apply(categorize)
    return clean_df


# ---------------------------------------------------------
# Helper Functions: SQLite Database Operations (All 20 Columns + ID & Age)
# ---------------------------------------------------------
def get_connection():
    return sqlite3.connect(DB_NAME)


def init_database(df):
    conn = get_connection()
    cursor = conn.cursor()

    # Check if an older table schema exists (fewer than 22 columns); if so, rebuild it
    cursor.execute("PRAGMA table_info(students)")
    existing_cols = [col[1] for col in cursor.fetchall()]
    if existing_cols and len(existing_cols) < 22:
        cursor.execute("DROP TABLE students")
        conn.commit()

    # Create students table with Student_ID, Age, and all 20 dataset columns
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            Student_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Gender TEXT,
            Age INTEGER,
            Hours_Studied INTEGER,
            Attendance INTEGER,
            Exam_Score INTEGER,
            Parental_Involvement TEXT,
            Access_to_Resources TEXT,
            Extracurricular_Activities TEXT,
            Sleep_Hours INTEGER,
            Previous_Scores INTEGER,
            Motivation_Level TEXT,
            Internet_Access TEXT,
            Tutoring_Sessions INTEGER,
            Family_Income TEXT,
            Teacher_Quality TEXT,
            School_Type TEXT,
            Peer_Influence TEXT,
            Physical_Activity INTEGER,
            Learning_Disabilities TEXT,
            Parental_Education_Level TEXT,
            Distance_from_Home TEXT
        )
    """)

    # Insert dataset records only if the table is empty
    cursor.execute("SELECT COUNT(*) FROM students")
    count = cursor.fetchone()[0]

    if count == 0:
        records = []
        for _, row in df.iterrows():
            records.append((
                str(row["Gender"]),
                18,  # Default age because original dataset has no Age column
                int(row["Hours_Studied"]),
                int(row["Attendance"]),
                int(row["Exam_Score"]),
                str(row["Parental_Involvement"]),
                str(row["Access_to_Resources"]),
                str(row["Extracurricular_Activities"]),
                int(row["Sleep_Hours"]),
                int(row["Previous_Scores"]),
                str(row["Motivation_Level"]),
                str(row["Internet_Access"]),
                int(row["Tutoring_Sessions"]),
                str(row["Family_Income"]),
                str(row["Teacher_Quality"]),
                str(row["School_Type"]),
                str(row["Peer_Influence"]),
                int(row["Physical_Activity"]),
                str(row["Learning_Disabilities"]),
                str(row["Parental_Education_Level"]),
                str(row["Distance_from_Home"])
            ))

        cursor.executemany("""
            INSERT INTO students (
                Gender, Age, Hours_Studied, Attendance, Exam_Score,
                Parental_Involvement, Access_to_Resources, Extracurricular_Activities,
                Sleep_Hours, Previous_Scores, Motivation_Level, Internet_Access,
                Tutoring_Sessions, Family_Income, Teacher_Quality, School_Type,
                Peer_Influence, Physical_Activity, Learning_Disabilities,
                Parental_Education_Level, Distance_from_Home
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, records)
        conn.commit()

    conn.close()


def fetch_all_students():
    conn = get_connection()
    query = "SELECT * FROM students ORDER BY Student_ID DESC"
    df_db = pd.read_sql_query(query, conn)
    conn.close()
    return df_db


def add_student(gender, age, hours, attendance, score, parental, resources, motivation):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO students (
            Gender, Age, Hours_Studied, Attendance, Exam_Score,
            Parental_Involvement, Access_to_Resources, Extracurricular_Activities,
            Sleep_Hours, Previous_Scores, Motivation_Level, Internet_Access,
            Tutoring_Sessions, Family_Income, Teacher_Quality, School_Type,
            Peer_Influence, Physical_Activity, Learning_Disabilities,
            Parental_Education_Level, Distance_from_Home
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        gender, age, hours, attendance, score,
        parental, resources, "No",
        7, score, motivation, "Yes",
        0, "Medium", "Medium", "Public",
        "Neutral", 3, "No",
        "High School", "Near"
    ))
    conn.commit()
    conn.close()


def search_student(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students WHERE Student_ID = ?", (student_id,))
    row = cursor.fetchone()
    columns = [desc[0] for desc in cursor.description]
    conn.close()
    if row:
        return pd.DataFrame([row], columns=columns)
    return None


def update_student(student_id, gender, age, hours, attendance, score, parental, resources, motivation):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE students
        SET Gender = ?, Age = ?, Hours_Studied = ?, Attendance = ?, Exam_Score = ?,
            Parental_Involvement = ?, Access_to_Resources = ?, Motivation_Level = ?
        WHERE Student_ID = ?
    """, (gender, age, hours, attendance, score, parental, resources, motivation, student_id))
    updated = cursor.rowcount
    conn.commit()
    conn.close()
    return updated > 0


def delete_student(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE Student_ID = ?", (student_id,))
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted > 0


# Load data and initialize database
raw_df = load_raw_data()
df = preprocess_data(raw_df)
init_database(df)

# Sidebar Navigation
module = st.sidebar.radio(
    "Select Module",
    [
        "1. NumPy & Pandas Analysis",
        "2. Data Exploration & Visualization",
        "3. Database Management (SQLite CRUD)"
    ]
)

# =========================================================
# MODULE 1: NUMPY AND PANDAS
# =========================================================
if module == "1. NumPy & Pandas Analysis":
    st.header("Module 1: NumPy and Pandas Data Analysis")

    # 1. First 10 student records
    st.subheader("1. First 10 Student Records")
    st.dataframe(raw_df.head(10), use_container_width=True, hide_index=True)

    # 2. Dataset Information
    st.subheader("2. Dataset Information")
    st.write(f"**Rows:** {raw_df.shape[0]} | **Columns:** {raw_df.shape[1]}")
    info_df = pd.DataFrame({
        "Column Name": raw_df.columns,
        "Non-Null Count": raw_df.notnull().sum().values,
        "Null Count": raw_df.isnull().sum().values,
        "Data Type": raw_df.dtypes.astype(str).values
    })
    st.dataframe(info_df, use_container_width=True, hide_index=True)

    # 3. Missing Values Identification & Handling
    st.subheader("3. Missing Values Identification and Handling")
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Missing Values Before Cleaning:**")
        before_missing = raw_df.isnull().sum()
        st.dataframe(before_missing[before_missing > 0].rename("Missing Count"))
    with col2:
        st.write("**Missing Values After Cleaning (Filled with Mode/Median):**")
        after_missing = df[before_missing[before_missing > 0].index].isnull().sum()
        st.dataframe(after_missing.rename("Missing Count"))

    # 4. NumPy Calculations
    st.subheader("4. Statistical Calculations using NumPy")
    exam_scores = df["Exam_Score"].to_numpy()
    hours_studied = df["Hours_Studied"].to_numpy()

    mean_score = np.mean(exam_scores)
    median_score = np.median(exam_scores)
    std_score = np.std(exam_scores)
    min_hours = np.min(hours_studied)
    max_hours = np.max(hours_studied)
    above_80_count = int(np.sum(exam_scores > 80))

    c1, c2, c3 = st.columns(3)
    c1.metric("Mean Exam Score", f"{mean_score:.2f}")
    c2.metric("Median Exam Score", f"{median_score:.2f}")
    c3.metric("Std Dev of Exam Score", f"{std_score:.2f}")

    c4, c5, c6 = st.columns(3)
    c4.metric("Min Hours Studied", f"{min_hours}")
    c5.metric("Max Hours Studied", f"{max_hours}")
    c6.metric("Students Scoring Above 80", f"{above_80_count}")

    # 5. New Columns (all records)
    st.subheader("5. Dataset with New Columns (Study_Efficiency & Performance_Category)")
    st.dataframe(
        df[["Hours_Studied", "Attendance", "Exam_Score", "Study_Efficiency", "Performance_Category"]],
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# MODULE 2: DATA EXPLORATION AND VISUALIZATION
# =========================================================
elif module == "2. Data Exploration & Visualization":
    st.header("Module 2: Interactive Data Exploration & Visualization")

    # Sidebar Filters
    st.sidebar.subheader("Filter Students")
    gender_filter = st.sidebar.multiselect(
        "Gender",
        options=df["Gender"].unique().tolist(),
        default=df["Gender"].unique().tolist()
    )
    parental_filter = st.sidebar.multiselect(
        "Parental Involvement",
        options=df["Parental_Involvement"].unique().tolist(),
        default=df["Parental_Involvement"].unique().tolist()
    )
    resources_filter = st.sidebar.multiselect(
        "Access to Resources",
        options=df["Access_to_Resources"].unique().tolist(),
        default=df["Access_to_Resources"].unique().tolist()
    )
    motivation_filter = st.sidebar.multiselect(
        "Motivation Level",
        options=df["Motivation_Level"].unique().tolist(),
        default=df["Motivation_Level"].unique().tolist()
    )

    # Apply Filters
    filtered_df = df[
        (df["Gender"].isin(gender_filter)) &
        (df["Parental_Involvement"].isin(parental_filter)) &
        (df["Access_to_Resources"].isin(resources_filter)) &
        (df["Motivation_Level"].isin(motivation_filter))
    ]

    if filtered_df.empty:
        st.warning("No student records match the selected filters.")
    else:
        # 1. Overall Student Statistics
        st.subheader("1. Overall Student Statistics")
        m1, m2, m3 = st.columns(3)
        m1.metric("Average Exam Score", f"{filtered_df['Exam_Score'].mean():.2f}")
        m2.metric("Average Attendance (%)", f"{filtered_df['Attendance'].mean():.2f}")
        m3.metric("Average Study Hours", f"{filtered_df['Hours_Studied'].mean():.2f}")

        # 2. Visualizations using Matplotlib
        st.subheader("2. Visualizations")
        row1_col1, row1_col2 = st.columns(2)

        # Bar Chart: Average Exam Score by Gender
        with row1_col1:
            st.write("**Average Exam Score by Gender**")
            avg_by_gender = filtered_df.groupby("Gender")["Exam_Score"].mean()
            fig1, ax1 = plt.subplots()
            ax1.bar(avg_by_gender.index, avg_by_gender.values, color=["skyblue", "lightcoral"])
            ax1.set_xlabel("Gender")
            ax1.set_ylabel("Average Exam Score")
            ax1.set_title("Average Exam Score by Gender")
            st.pyplot(fig1)
            plt.close(fig1)

        # Pie Chart: Distribution across Performance Categories
        with row1_col2:
            st.write("**Student Distribution by Performance Category**")
            category_counts = filtered_df["Performance_Category"].value_counts()
            fig2, ax2 = plt.subplots()
            ax2.pie(category_counts.values, labels=category_counts.index, autopct="%1.1f%%", startangle=90)
            ax2.set_title("Performance Category Distribution")
            st.pyplot(fig2)
            plt.close(fig2)

        row2_col1, row2_col2 = st.columns(2)

        # Histogram: Distribution of Exam Scores
        with row2_col1:
            st.write("**Distribution of Student Exam Scores**")
            fig3, ax3 = plt.subplots()
            ax3.hist(filtered_df["Exam_Score"], bins=20, color="mediumseagreen", edgecolor="black")
            ax3.set_xlabel("Exam Score")
            ax3.set_ylabel("Number of Students")
            ax3.set_title("Histogram of Exam Scores")
            st.pyplot(fig3)
            plt.close(fig3)

        # Scatter Plot: Hours Studied vs Exam Score
        with row2_col2:
            st.write("**Hours Studied vs Exam Score**")
            fig4, ax4 = plt.subplots()
            ax4.scatter(filtered_df["Hours_Studied"], filtered_df["Exam_Score"], alpha=0.5, color="steelblue")
            ax4.set_xlabel("Hours Studied")
            ax4.set_ylabel("Exam Score")
            ax4.set_title("Hours Studied vs Exam Score")
            st.pyplot(fig4)
            plt.close(fig4)

        row3_col1, row3_col2 = st.columns(2)

        # Bar Chart: Average Exam Score by Access to Resources
        with row3_col1:
            st.write("**Average Exam Score by Access to Resources**")
            avg_by_resources = filtered_df.groupby("Access_to_Resources")["Exam_Score"].mean()
            fig5, ax5 = plt.subplots()
            ax5.bar(avg_by_resources.index, avg_by_resources.values, color=["cornflowerblue", "gold", "salmon"])
            ax5.set_xlabel("Access to Resources")
            ax5.set_ylabel("Average Exam Score")
            ax5.set_title("Average Exam Score by Access to Resources")
            st.pyplot(fig5)
            plt.close(fig5)

        # Bar Chart: Average Exam Score by Motivation Level
        with row3_col2:
            st.write("**Average Exam Score by Motivation Level**")
            avg_by_motivation = filtered_df.groupby("Motivation_Level")["Exam_Score"].mean()
            fig6, ax6 = plt.subplots()
            ax6.bar(avg_by_motivation.index, avg_by_motivation.values, color=["mediumpurple", "lightgreen", "orange"])
            ax6.set_xlabel("Motivation Level")
            ax6.set_ylabel("Average Exam Score")
            ax6.set_title("Average Exam Score by Motivation Level")
            st.pyplot(fig6)
            plt.close(fig6)

        # 3. Comparative Summary Table: Average Exam Score by Parental Involvement
        st.subheader("3. Average Exam Score by Parental Involvement")
        summary_table = (
            filtered_df.groupby("Parental_Involvement")["Exam_Score"]
            .agg(["count", "mean", "min", "max"])
            .reset_index()
        )
        summary_table.columns = ["Parental Involvement", "Student Count", "Average Exam Score", "Min Score", "Max Score"]
        summary_table["Average Exam Score"] = summary_table["Average Exam Score"].round(2)
        st.dataframe(summary_table, use_container_width=True, hide_index=True)

        # 4. Download Filtered Records as CSV
        st.subheader("4. Download Filtered Data")
        csv_data = filtered_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered Student Records (CSV)",
            data=csv_data,
            file_name="filtered_student_records.csv",
            mime="text/csv"
        )


# =========================================================
# MODULE 3: DATABASE PROGRAMMING AND GUI (SQLITE CRUD)
# =========================================================
elif module == "3. Database Management (SQLite CRUD)":
    st.header("Module 3: Student Database Management (SQLite)")
    st.info("Note: The original dataset does not contain an Age column, so Age is set to 18 by default for all imported student records.")

    operation = st.selectbox(
        "Choose Database Operation",
        ["View All Students (Read)", "Add New Student (Create)", "Search Student by ID", "Update Student", "Delete Student"]
    )

    # READ
    if operation == "View All Students (Read)":
        st.subheader("All Student Records in SQLite Database")
        db_df = fetch_all_students()
        st.write(f"**Total Records:** {len(db_df)}")
        st.dataframe(db_df, use_container_width=True, hide_index=True)

    # CREATE
    elif operation == "Add New Student (Create)":
        st.subheader("Add a New Student Record")
        with st.form("add_student_form"):
            gender = st.selectbox("Gender", VALID_GENDERS)
            age = st.number_input("Age", min_value=10, max_value=30, value=18, step=1)
            hours = st.number_input("Hours Studied", min_value=0, max_value=100, value=20, step=1)
            attendance = st.number_input("Attendance (%)", min_value=0, max_value=100, value=85, step=1)
            score = st.number_input("Exam Score", min_value=0, max_value=100, value=75, step=1)
            parental = st.selectbox("Parental Involvement", VALID_LEVELS)
            resources = st.selectbox("Access to Resources", VALID_LEVELS)
            motivation = st.selectbox("Motivation Level", VALID_LEVELS)

            submitted = st.form_submit_button("Add Student")
            if submitted:
                errors = validate_student_data(
                    gender, int(age), int(hours), int(attendance), int(score),
                    parental, resources, motivation
                )
                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    add_student(
                        gender, int(age), int(hours), int(attendance), int(score),
                        parental, resources, motivation
                    )
                    st.success("New student record added successfully!")

        st.subheader("Updated Student Records (Newest First)")
        st.dataframe(fetch_all_students().head(20), use_container_width=True, hide_index=True)

    # SEARCH
    elif operation == "Search Student by ID":
        st.subheader("Search Student Details by Student ID")
        search_id = st.number_input("Enter Student ID", min_value=1, value=1, step=1)
        if st.button("Search"):
            if search_id < 1:
                st.error("Student ID must be a positive number.")
            else:
                result = search_student(int(search_id))
                if result is not None:
                    st.success(f"Student ID {int(search_id)} found:")
                    st.dataframe(result, use_container_width=True, hide_index=True)
                else:
                    st.error(f"No student found with ID {int(search_id)}.")

    # UPDATE
    elif operation == "Update Student":
        st.subheader("Update Student Details by Student ID")
        update_id = st.number_input("Enter Student ID to Update", min_value=1, value=1, step=1)

        existing = search_student(int(update_id))
        if existing is not None:
            st.write("**Current Record:**")
            st.dataframe(existing, use_container_width=True, hide_index=True)

            with st.form("update_student_form"):
                curr_gender = existing["Gender"].iloc[0]
                curr_age = max(10, min(30, int(existing["Age"].iloc[0])))
                curr_hours = max(0, min(100, int(existing["Hours_Studied"].iloc[0])))
                curr_attendance = max(0, min(100, int(existing["Attendance"].iloc[0])))
                curr_score = max(0, min(100, int(existing["Exam_Score"].iloc[0])))
                curr_parental = existing["Parental_Involvement"].iloc[0]
                curr_resources = existing["Access_to_Resources"].iloc[0]
                curr_motivation = existing["Motivation_Level"].iloc[0]

                gender = st.selectbox(
                    "Gender",
                    VALID_GENDERS,
                    index=VALID_GENDERS.index(curr_gender) if curr_gender in VALID_GENDERS else 0
                )
                age = st.number_input("Age", min_value=10, max_value=30, value=curr_age, step=1)
                hours = st.number_input("Hours Studied", min_value=0, max_value=100, value=curr_hours, step=1)
                attendance = st.number_input("Attendance (%)", min_value=0, max_value=100, value=curr_attendance, step=1)
                score = st.number_input("Exam Score", min_value=0, max_value=100, value=curr_score, step=1)
                parental = st.selectbox(
                    "Parental Involvement",
                    VALID_LEVELS,
                    index=VALID_LEVELS.index(curr_parental) if curr_parental in VALID_LEVELS else 0
                )
                resources = st.selectbox(
                    "Access to Resources",
                    VALID_LEVELS,
                    index=VALID_LEVELS.index(curr_resources) if curr_resources in VALID_LEVELS else 0
                )
                motivation = st.selectbox(
                    "Motivation Level",
                    VALID_LEVELS,
                    index=VALID_LEVELS.index(curr_motivation) if curr_motivation in VALID_LEVELS else 0
                )

                update_btn = st.form_submit_button("Update Student")
                if update_btn:
                    errors = validate_student_data(
                        gender, int(age), int(hours), int(attendance), int(score),
                        parental, resources, motivation
                    )
                    if errors:
                        for err in errors:
                            st.error(err)
                    else:
                        if update_student(
                            int(update_id), gender, int(age), int(hours), int(attendance),
                            int(score), parental, resources, motivation
                        ):
                            st.success(f"Student ID {int(update_id)} updated successfully!")
                            st.write("**Updated Record:**")
                            st.dataframe(search_student(int(update_id)), use_container_width=True, hide_index=True)

            st.subheader("Updated Student Records (Newest First)")
            st.dataframe(fetch_all_students().head(20), use_container_width=True, hide_index=True)
        else:
            st.warning(f"No student found with ID {int(update_id)}. Enter a valid Student ID.")

    # DELETE
    elif operation == "Delete Student":
        st.subheader("Delete Student Record by Student ID")
        delete_id = st.number_input("Enter Student ID to Delete", min_value=1, value=1, step=1)
        if st.button("Delete Student"):
            if delete_id < 1:
                st.error("Student ID must be a positive number.")
            elif delete_student(int(delete_id)):
                st.success(f"Student ID {int(delete_id)} deleted successfully!")
            else:
                st.error(f"No student found with ID {int(delete_id)}.")

        st.subheader("Updated Student Records (Newest First)")
        st.dataframe(fetch_all_students().head(20), use_container_width=True, hide_index=True)
