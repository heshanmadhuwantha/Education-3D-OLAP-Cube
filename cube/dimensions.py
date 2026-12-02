
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = PROJECT_ROOT / "output" / "processed_students.csv"
OUTPUT_DIR = PROJECT_ROOT / "output" / "dimensions"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Descriptive attributes only.
# Numeric grades and semester performance measures
# will be stored in Fact_Student.
DIMENSION_COLUMNS = {
    "Dim_Student": [
        "Student_ID",
        "Age at enrollment",
        "Age_Group",
        "Gender",
        "Marital status",
        "Nacionality",
        "Displaced",
        "Educational special needs",
        "International"
    ],

    "Dim_Academic": [
        "Application mode",
        "Application order",
        "Course",
        "Daytime/evening attendance",
        "Previous qualification",
        "Mother's qualification",
        "Father's qualification",
        "Mother's occupation",
        "Father's occupation"
    ],

    "Dim_Financial": [
        "Debtor",
        "Tuition fees up to date",
        "Scholarship holder"
    ],

    "Dim_Outcome": [
        "Target"
    ]
}


def classify_performance(enrolled, approved):
    """Create a categorical semester approval status."""

    if enrolled == 0:
        return "No Enrolment"

    if approved == 0:
        return "No Approvals"

    if approved >= enrolled:
        return "All Approved"

    return "Partially Approved"


def build_performance_dimension(df):

    performance = pd.DataFrame()

    performance["Semester_1_Status"] = [
        classify_performance(enrolled, approved)
        for enrolled, approved in zip(
            df["Curricular units 1st sem (enrolled)"],
            df["Curricular units 1st sem (approved)"]
        )
    ]

    performance["Semester_2_Status"] = [
        classify_performance(enrolled, approved)
        for enrolled, approved in zip(
            df["Curricular units 2nd sem (enrolled)"],
            df["Curricular units 2nd sem (approved)"]
        )
    ]

    performance = (
        performance
        .drop_duplicates()
        .reset_index(drop=True)
    )

    performance.insert(
        0,
        "Performance_Key",
        range(1, len(performance) + 1)
    )

    return performance


def build_dimensions():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Processed dataset not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE)

    if "Student_ID" not in df.columns:
        raise ValueError("Student_ID column is missing.")

    if df["Student_ID"].duplicated().any():
        raise ValueError("Student_ID must be unique.")

    dimensions = {}

    print("\n========== STAR SCHEMA DIMENSION GENERATION ==========")

    # Generate the four descriptive dimensions.
    for dimension_name, columns in DIMENSION_COLUMNS.items():

        missing_columns = [
            col for col in columns
            if col not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"{dimension_name} missing columns: {missing_columns}"
            )

        dimension = (
            df[columns]
            .drop_duplicates()
            .reset_index(drop=True)
        )

        key_name = dimension_name.replace("Dim_", "") + "_Key"

        dimension.insert(
            0,
            key_name,
            range(1, len(dimension) + 1)
        )

        dimensions[dimension_name] = dimension

        output_file = OUTPUT_DIR / f"{dimension_name}.csv"
        dimension.to_csv(output_file, index=False)

        print(
            f"{dimension_name}: {len(dimension)} records"
        )

    # Generate the categorical performance dimension.
    performance_dimension = build_performance_dimension(df)

    dimensions["Dim_Performance"] = performance_dimension

    performance_file = OUTPUT_DIR / "Dim_Performance.csv"

    performance_dimension.to_csv(
        performance_file,
        index=False
    )

    print(
        f"Dim_Performance: {len(performance_dimension)} records"
    )

    # Validation
    print("\n========== DIMENSION VALIDATION ==========")

    assert len(dimensions["Dim_Student"]) == len(df), (
        "Student dimension does not contain all students."
    )

    assert dimensions["Dim_Student"]["Student_ID"].is_unique

    assert len(dimensions["Dim_Outcome"]) == 3, (
        "Expected three student outcome categories."
    )

    print(f"Source records: {len(df)}")
    print(f"Student dimension records: {len(dimensions['Dim_Student'])}")
    print("Student ID uniqueness: PASSED")
    print("Outcome category count: PASSED")

    print("\nAll dimension tables generated successfully.")

    return dimensions


if __name__ == "__main__":
    build_dimensions()
