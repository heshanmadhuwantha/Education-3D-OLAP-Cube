
from pathlib import Path
import json
import pandas as pd

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SOURCE_FILE = PROJECT_ROOT / "data" / "data.csv"
OUTPUT_DIR = PROJECT_ROOT / "output"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 1. LOAD SOURCE DATA
# --------------------------------------------------

def load_dataset():

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {SOURCE_FILE}"
        )

    df = pd.read_csv(SOURCE_FILE, sep=";")

    print("\n========== DATASET LOADING ==========")
    print(f"Records: {len(df)}")
    print(f"Columns: {len(df.columns)}")

    return df


# --------------------------------------------------
# 2. CLEAN COLUMN NAMES
# --------------------------------------------------

def clean_column_names(df):

    df.columns = (
        df.columns
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

    print("\nColumn names cleaned successfully.")

    return df


# --------------------------------------------------
# 3. CREATE AGE GROUPS
# --------------------------------------------------


def create_age_group(age):

    if pd.isna(age):
        return "Unknown"

    age = int(age)

    if age <= 20:
        return "18-20"

    elif age <= 25:
        return "21-25"

    elif age <= 30:
        return "26-30"

    else:
        return "31+"



# --------------------------------------------------
# 4. TRANSFORM DIMENSION ATTRIBUTES
# --------------------------------------------------

def transform_dimensions(df):

    # Gender mapping from source dataset
    gender_mapping = {
        0: "Female",
        1: "Male"
    }

    df["Gender"] = df["Gender"].map(
        gender_mapping
    ).fillna("Unknown")

    # Age group
    df["Age_Group"] = (
        df["Age at enrollment"]
        .apply(create_age_group)
    )

    # Standardize outcome labels
    df["Target"] = (
        df["Target"]
        .astype("string")
        .str.strip()
    )

    # Generate unique row identifier
    df.insert(
        0,
        "Student_ID",
        range(1, len(df) + 1)
    )

    print("\nDimension attributes created.")

    return df


# --------------------------------------------------
# 5. DATA QUALITY ASSESSMENT
# --------------------------------------------------

def assess_data_quality(df):

    missing_values = (
        df.isnull()
        .sum()
        .to_dict()
    )

    duplicate_records = int(
        df.duplicated().sum()
    )

    invalid_gender = int(
        (df["Gender"] == "Unknown").sum()
    )

    invalid_age = int(
        (df["Age_Group"] == "Unknown").sum()
    )

    outcome_counts = (
        df["Target"]
        .value_counts()
        .to_dict()
    )

    age_group_counts = (
        df["Age_Group"]
        .value_counts()
        .to_dict()
    )

    gender_counts = (
        df["Gender"]
        .value_counts()
        .to_dict()
    )

    report = {
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "missing_values": {
            k: int(v)
            for k, v in missing_values.items()
        },
        "duplicate_records": duplicate_records,
        "invalid_gender_records": invalid_gender,
        "invalid_age_records": invalid_age,
        "outcome_distribution": {
            k: int(v)
            for k, v in outcome_counts.items()
        },
        "age_group_distribution": {
            k: int(v)
            for k, v in age_group_counts.items()
        },
        "gender_distribution": {
            k: int(v)
            for k, v in gender_counts.items()
        }
    }

    report_path = (
        OUTPUT_DIR / "data_quality_report.json"
    )

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n========== DATA QUALITY ==========")
    print("Missing values:", sum(missing_values.values()))
    print("Duplicate records:", duplicate_records)
    print("Invalid gender records:", invalid_gender)
    print("Invalid age records:", invalid_age)

    return report


# --------------------------------------------------
# 6. SAVE PROCESSED DATASET
# --------------------------------------------------

def save_processed_data(df):

    output_file = (
        OUTPUT_DIR / "processed_students.csv"
    )

    df.to_csv(
        output_file,
        index=False
    )

    print("\nProcessed dataset saved:")
    print(output_file)

    return output_file


# --------------------------------------------------
# 7. MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\n======================================")
    print(" EDUCATION OLAP - DATA PREPROCESSING")
    print("======================================")

    df = load_dataset()

    df = clean_column_names(df)

    original_records = len(df)

    df = transform_dimensions(df)

    report = assess_data_quality(df)

    assert len(df) == original_records, (
        "Record count changed during preprocessing!"
    )

    save_processed_data(df)

    print("\n========== AGE GROUPS ==========")
    print(df["Age_Group"].value_counts())

    print("\n========== GENDER ==========")
    print(df["Gender"].value_counts())

    print("\n========== OUTCOMES ==========")
    print(df["Target"].value_counts())

    print("\n======================================")
    print(" PREPROCESSING COMPLETED SUCCESSFULLY")
    print("======================================")


if __name__ == "__main__":
    main()
