
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SOURCE_FILE = PROJECT_ROOT / "output" / "processed_students.csv"
DIMENSION_DIR = PROJECT_ROOT / "output" / "dimensions"
OUTPUT_DIR = PROJECT_ROOT / "output"

OUTPUT_FILE = OUTPUT_DIR / "Fact_Student.csv"


ACADEMIC_COLUMNS = [
    "Application mode",
    "Application order",
    "Course",
    "Daytime/evening attendance",
    "Previous qualification",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation"
]

FINANCIAL_COLUMNS = [
    "Debtor",
    "Tuition fees up to date",
    "Scholarship holder"
]

PERFORMANCE_MEASURES = [
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
    "Curricular units 2nd sem (credited)",
    "Curricular units 2nd sem (enrolled)",
    "Curricular units 2nd sem (evaluations)",
    "Curricular units 2nd sem (approved)",
    "Curricular units 2nd sem (grade)",
    "Curricular units 2nd sem (without evaluations)"
]

OTHER_MEASURES = [
    "Previous qualification (grade)",
    "Admission grade",
    "Unemployment rate",
    "Inflation rate",
    "GDP"
]

MEASURE_COLUMNS = PERFORMANCE_MEASURES + OTHER_MEASURES


def classify_performance(enrolled, approved):

    if enrolled == 0:
        return "No Enrolment"

    if approved == 0:
        return "No Approvals"

    if approved >= enrolled:
        return "All Approved"

    return "Partially Approved"


def build_fact_table():

    print("\n========== FACT TABLE GENERATION ==========")

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(SOURCE_FILE)

    df = pd.read_csv(SOURCE_FILE)

    if len(df) != 4424:
        print(
            f"Notice: Source currently contains {len(df)} records."
        )

    if df["Student_ID"].duplicated().any():
        raise ValueError("Duplicate Student_ID values found.")

    # 1. Attach Student_Key
    student_dim = pd.read_csv(
        DIMENSION_DIR / "Dim_Student.csv"
    )

    fact = df[["Student_ID"]].merge(
        student_dim[["Student_Key", "Student_ID"]],
        on="Student_ID",
        how="left",
        validate="one_to_one"
    )

    # 2. Attach Academic_Key
    academic_dim = pd.read_csv(
        DIMENSION_DIR / "Dim_Academic.csv"
    )

    academic_lookup = academic_dim[
        ["Academic_Key"] + ACADEMIC_COLUMNS
    ]

    fact = fact.merge(
        df[["Student_ID"] + ACADEMIC_COLUMNS].merge(
            academic_lookup,
            on=ACADEMIC_COLUMNS,
            how="left",
            validate="many_to_one"
        )[["Student_ID", "Academic_Key"]],
        on="Student_ID",
        how="left",
        validate="one_to_one"
    )

    # 3. Attach Financial_Key
    financial_dim = pd.read_csv(
        DIMENSION_DIR / "Dim_Financial.csv"
    )

    financial_lookup = financial_dim[
        ["Financial_Key"] + FINANCIAL_COLUMNS
    ]

    financial_mapping = df[
        ["Student_ID"] + FINANCIAL_COLUMNS
    ].merge(
        financial_lookup,
        on=FINANCIAL_COLUMNS,
        how="left",
        validate="many_to_one"
    )[["Student_ID", "Financial_Key"]]

    fact = fact.merge(
        financial_mapping,
        on="Student_ID",
        how="left",
        validate="one_to_one"
    )

    # 4. Attach Outcome_Key
    outcome_dim = pd.read_csv(
        DIMENSION_DIR / "Dim_Outcome.csv"
    )

    outcome_mapping = df[
        ["Student_ID", "Target"]
    ].merge(
        outcome_dim[["Outcome_Key", "Target"]],
        on="Target",
        how="left",
        validate="many_to_one"
    )[["Student_ID", "Outcome_Key"]]

    fact = fact.merge(
        outcome_mapping,
        on="Student_ID",
        how="left",
        validate="one_to_one"
    )

    # 5. Attach Performance_Key
    performance_dim = pd.read_csv(
        DIMENSION_DIR / "Dim_Performance.csv"
    )

    df["Semester_1_Status"] = [
        classify_performance(enrolled, approved)
        for enrolled, approved in zip(
            df["Curricular units 1st sem (enrolled)"],
            df["Curricular units 1st sem (approved)"]
        )
    ]

    df["Semester_2_Status"] = [
        classify_performance(enrolled, approved)
        for enrolled, approved in zip(
            df["Curricular units 2nd sem (enrolled)"],
            df["Curricular units 2nd sem (approved)"]
        )
    ]

    performance_mapping = df[
        ["Student_ID", "Semester_1_Status", "Semester_2_Status"]
    ].merge(
        performance_dim,
        on=["Semester_1_Status", "Semester_2_Status"],
        how="left",
        validate="many_to_one"
    )[["Student_ID", "Performance_Key"]]

    fact = fact.merge(
        performance_mapping,
        on="Student_ID",
        how="left",
        validate="one_to_one"
    )

    # 6. Add measures
    fact["Student_Count"] = 1

    measures = df[["Student_ID"] + MEASURE_COLUMNS]

    fact = fact.merge(
        measures,
        on="Student_ID",
        how="left",
        validate="one_to_one"
    )

    # 7. Final column arrangement
    foreign_keys = [
        "Student_Key",
        "Academic_Key",
        "Financial_Key",
        "Outcome_Key",
        "Performance_Key"
    ]

    fact = fact[
        ["Student_ID"] +
        foreign_keys +
        ["Student_Count"] +
        MEASURE_COLUMNS
    ]

    # 8. Validate foreign keys
    print("\n========== FACT TABLE VALIDATION ==========")

    for key in foreign_keys:

        missing = int(fact[key].isna().sum())

        print(f"{key}: {len(fact) - missing}/{len(fact)} mapped")

        if missing > 0:
            raise ValueError(
                f"{missing} records have missing {key} values."
            )

    if len(fact) != len(df):
        raise ValueError("Fact table record count mismatch.")

    if fact["Student_ID"].duplicated().any():
        raise ValueError("Fact table contains duplicate students.")

    # 9. Save
    fact.to_csv(OUTPUT_FILE, index=False)

    print(f"\nFact records: {len(fact)}")
    print(f"Total student count: {fact['Student_Count'].sum()}")
    print(f"Total columns: {len(fact.columns)}")
    print(f"Saved: {OUTPUT_FILE}")

    print("\nFACT TABLE GENERATED SUCCESSFULLY.")

    return fact


if __name__ == "__main__":
    build_fact_table()
