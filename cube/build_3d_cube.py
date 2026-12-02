
import json
from pathlib import Path
from itertools import product

import pandas as pd

from cube.olap_engine import load_cube_data


# =========================================================
# PROJECT PATHS
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "output"
OLAP_DIR = OUTPUT_DIR / "olap"
WEB_DIR = PROJECT_ROOT / "web"

OLAP_DIR.mkdir(parents=True, exist_ok=True)
WEB_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# DIMENSION MEMBERS
# =========================================================

AGE_GROUPS = [
    "18-20",
    "21-25",
    "26-30",
    "31+"
]

GENDERS = [
    "Female",
    "Male"
]

OUTCOMES = [
    "Graduate",
    "Dropout",
    "Enrolled"
]


# =========================================================
# BUILD 3D OLAP CUBE
# =========================================================

def build_cube():

    print("\n========== BUILDING 3D OLAP CUBE ==========")

    # Load validated OLAP data
    df = load_cube_data()

    # Aggregate student counts
    aggregated = (
        df.groupby(
            ["Age_Group", "Gender", "Target"]
        )["Student_Count"]
        .sum()
    )

    # Generate all possible combinations
    combinations = list(
        product(AGE_GROUPS, GENDERS, OUTCOMES)
    )

    cube_data = []

    for age, gender, outcome in combinations:

        count = int(
            aggregated.get((age, gender, outcome), 0)
        )

        cube_data.append({
            "age_group": age,
            "gender": gender,
            "outcome": outcome,
            "student_count": count,
            "x": AGE_GROUPS.index(age),
            "y": GENDERS.index(gender),
            "z": OUTCOMES.index(outcome)
        })

    # =====================================================
    # VALIDATION
    # =====================================================

    total_students = sum(
        cell["student_count"] for cell in cube_data
    )

    expected_cells = (
        len(AGE_GROUPS)
        * len(GENDERS)
        * len(OUTCOMES)
    )

    if len(cube_data) != expected_cells:
        raise ValueError(
            f"Expected {expected_cells} cube cells, "
            f"found {len(cube_data)}"
        )

    if total_students != 4424:
        raise ValueError(
            f"Expected 4424 students, found {total_students}"
        )

    # Check that all dimension members are represented
    actual_ages = set(df["Age_Group"].unique())
    actual_genders = set(df["Gender"].unique())
    actual_outcomes = set(df["Target"].unique())

    if not actual_ages.issubset(set(AGE_GROUPS)):
        raise ValueError("Unexpected age group found in source data.")

    if not actual_genders.issubset(set(GENDERS)):
        raise ValueError("Unexpected gender found in source data.")

    if not actual_outcomes.issubset(set(OUTCOMES)):
        raise ValueError("Unexpected outcome found in source data.")

    # =====================================================
    # JSON STRUCTURE
    # =====================================================

    result = {
        "cube_name": "Education OLAP Cube",
        "description": (
            "Student distribution by age group, gender "
            "and academic outcome."
        ),
        "measure": "Student_Count",
        "total_students": total_students,
        "total_cells": len(cube_data),
        "dimensions": {
            "age_group": AGE_GROUPS,
            "gender": GENDERS,
            "outcome": OUTCOMES
        },
        "cells": cube_data
    }

    # =====================================================
    # SAVE JSON
    # =====================================================

    json_path = WEB_DIR / "cube_data.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    # =====================================================
    # SAVE CSV
    # =====================================================

    csv_path = OLAP_DIR / "3d_cube_data.csv"

    pd.DataFrame(cube_data).to_csv(
        csv_path,
        index=False
    )

    # =====================================================
    # FINAL VALIDATION REPORT
    # =====================================================

    print("\n========== 3D CUBE VALIDATION ==========")

    print(f"Age groups: {len(AGE_GROUPS)}")
    print(f"Genders: {len(GENDERS)}")
    print(f"Outcomes: {len(OUTCOMES)}")
    print(f"Cube cells: {len(cube_data)}")
    print(f"Total students: {total_students}")

    print("\n========== VALIDATION RESULTS ==========")

    print(
        f"24 cube cells: "
        f"{'PASSED' if len(cube_data) == 24 else 'FAILED'}"
    )

    print(
        f"4424 students: "
        f"{'PASSED' if total_students == 4424 else 'FAILED'}"
    )

    print(
        f"4 age groups: "
        f"{'PASSED' if len(AGE_GROUPS) == 4 else 'FAILED'}"
    )

    print(
        f"2 genders: "
        f"{'PASSED' if len(GENDERS) == 2 else 'FAILED'}"
    )

    print(
        f"3 outcomes: "
        f"{'PASSED' if len(OUTCOMES) == 3 else 'FAILED'}"
    )

    print(
        f"JSON generated: "
        f"{'PASSED' if json_path.exists() else 'FAILED'}"
    )

    print(
        f"CSV generated: "
        f"{'PASSED' if csv_path.exists() else 'FAILED'}"
    )

    print("\n========== GENERATED FILES ==========")
    print(json_path)
    print(csv_path)

    print("\n3D OLAP CUBE DATA GENERATED SUCCESSFULLY.")

    return result


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    build_cube()
