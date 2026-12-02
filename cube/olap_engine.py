
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "output"
DIMENSION_DIR = OUTPUT_DIR / "dimensions"
OLAP_DIR = OUTPUT_DIR / "olap"

FACT_FILE = OUTPUT_DIR / "Fact_Student.csv"

OLAP_DIR.mkdir(parents=True, exist_ok=True)


def load_cube_data():

    if not FACT_FILE.exists():
        raise FileNotFoundError(FACT_FILE)

    df = pd.read_csv(FACT_FILE)

    if df["Student_ID"].duplicated().any():
        raise ValueError("Duplicate Student_ID in fact table.")

    dimensions = [
        ("Dim_Student", "Student_Key", "Student_ID"),
        ("Dim_Academic", "Academic_Key", None),
        ("Dim_Financial", "Financial_Key", None),
        ("Dim_Outcome", "Outcome_Key", None),
        ("Dim_Performance", "Performance_Key", None)
    ]

    for name, key, excluded_column in dimensions:

        path = DIMENSION_DIR / f"{name}.csv"

        if not path.exists():
            raise FileNotFoundError(path)

        dimension = pd.read_csv(path)

        if key not in dimension.columns:
            raise ValueError(f"{key} missing from {name}")

        if dimension[key].duplicated().any():
            raise ValueError(f"Duplicate {key} in {name}")

        if excluded_column and excluded_column in dimension.columns:
            dimension = dimension.drop(columns=[excluded_column])

        df = df.merge(
            dimension,
            on=key,
            how="left",
            validate="many_to_one"
        )

        print(f"{name}: connected successfully")

    if len(df) != 4424:
        raise ValueError(f"Unexpected cube record count: {len(df)}")

    if df["Student_ID"].nunique() != len(df):
        raise ValueError("Student ID validation failed.")

    if df.isnull().any().any():
        raise ValueError("Missing values found after dimension joins.")

    return df


def roll_up(df, dimensions, measure="Student_Count", aggregation="sum"):

    return (
        df.groupby(dimensions, dropna=False)[measure]
        .agg(aggregation)
        .reset_index()
    )


def drill_down(df, dimensions, measure="Student_Count", aggregation="sum"):

    return roll_up(df, dimensions, measure, aggregation)


def slice_data(df, dimension, value):

    if dimension not in df.columns:
        raise ValueError(f"Unknown dimension: {dimension}")

    return df[df[dimension] == value].copy()


def dice_data(df, filters):

    result = df.copy()

    for dimension, values in filters.items():

        if dimension not in result.columns:
            raise ValueError(f"Unknown dimension: {dimension}")

        if not isinstance(values, (list, tuple, set)):
            values = [values]

        result = result[result[dimension].isin(values)]

    return result


def pivot_data(df, rows, columns, measure="Student_Count", aggregation="sum"):

    return pd.pivot_table(
        df,
        index=rows,
        columns=columns,
        values=measure,
        aggfunc=aggregation,
        fill_value=0
    )


def save_result(data, filename):

    data.to_csv(OLAP_DIR / filename, index=False)
    print(f"Saved: {filename}")


def run_olap_demo():

    print("\n========== EDUCATION OLAP CUBE ENGINE ==========")

    df = load_cube_data()

    print("\n========== CUBE VALIDATION ==========")
    print(f"Cube records: {len(df)}")
    print(f"Unique students: {df['Student_ID'].nunique()}")

    # 1. ROLL-UP
    print("\n========== 1. ROLL-UP ==========")

    rollup_result = roll_up(df, ["Age_Group", "Target"])

    print(rollup_result.to_string(index=False))
    save_result(rollup_result, "rollup_age_outcome.csv")

    # 2. DRILL-DOWN
    print("\n========== 2. DRILL-DOWN ==========")

    drilldown_result = drill_down(
        df,
        ["Age_Group", "Gender", "Target"]
    )

    print(drilldown_result.to_string(index=False))
    save_result(drilldown_result, "drilldown_age_gender_outcome.csv")

    # 3. SLICE
    print("\n========== 3. SLICE ==========")

    slice_result = slice_data(df, "Gender", "Female")

    print(f"Female student records: {len(slice_result)}")
    print(slice_result["Target"].value_counts().to_string())

    save_result(slice_result, "slice_female.csv")

    # 4. DICE
    print("\n========== 4. DICE ==========")

    dice_result = dice_data(
        df,
        {
            "Gender": ["Female", "Male"],
            "Age_Group": ["18-20", "21-25"],
            "Target": ["Graduate", "Dropout"]
        }
    )

    print(f"Dice result records: {len(dice_result)}")

    save_result(dice_result, "dice_result.csv")

    # 5. PIVOT
    print("\n========== 5. PIVOT ==========")

    pivot_result = pivot_data(
        df,
        rows=["Age_Group", "Gender"],
        columns="Target"
    )

    print(pivot_result.to_string())

    pivot_result.to_csv(
        OLAP_DIR / "pivot_age_gender_outcome.csv"
    )

    print("Saved: pivot_age_gender_outcome.csv")

    # FINAL VALIDATION
    print("\n========== FINAL OLAP VALIDATION ==========")

    checks = {
        "Cube records": len(df) == 4424,
        "Unique students": df["Student_ID"].is_unique,
        "Roll-up total": rollup_result["Student_Count"].sum() == 4424,
        "Drill-down total": drilldown_result["Student_Count"].sum() == 4424,
        "Female count": len(slice_result) == 2868,
        "Pivot total": pivot_result.to_numpy().sum() == 4424
    }

    for name, passed in checks.items():

        print(f"{name}: {'PASSED' if passed else 'FAILED'}")

        if not passed:
            raise ValueError(f"Validation failed: {name}")

    print("\nALL OLAP OPERATIONS COMPLETED SUCCESSFULLY.")
    print(f"Results directory: {OLAP_DIR}")

    return df


if __name__ == "__main__":
    run_olap_demo()
