"""Clean a student performance CSV and create a small set of PNG charts.

Run from any directory with ``python src/analysis.py``. The input CSV is
discovered in the project root (or supplied with ``--input``); source files
are never modified.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

import matplotlib

matplotlib.use("Agg")  # Allow chart generation on machines without a display.
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def find_input(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Input CSV does not exist: {path}")
        return path

    candidates = sorted(
        p for p in PROJECT_ROOT.glob("*.csv")
        if p.name.lower() not in {"cleaned_data.csv", "cleaned.csv"}
    )
    if not candidates:
        raise FileNotFoundError(
            f"No input CSV found in {PROJECT_ROOT}. Add your CSV there or pass --input PATH."
        )
    if len(candidates) > 1:
        print("Multiple CSV files found; using " + candidates[0].name)
    return candidates[0]


def clean_data(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [re.sub(r"\s+", "_", str(col).strip()).lower() for col in df.columns]
    df = df.drop_duplicates()

    # Convert numeric-looking text columns without disturbing labels.
    for column in df.columns:
        if df[column].dtype == "object":
            stripped = df[column].astype("string").str.strip()
            parsed = pd.to_numeric(stripped.str.replace(",", "", regex=False), errors="coerce")
            nonempty = stripped.notna() & stripped.ne("")
            if nonempty.any() and parsed[nonempty].notna().mean() >= 0.85:
                df[column] = parsed
            else:
                df[column] = stripped.replace("", pd.NA)

    numeric_columns = list(df.select_dtypes(include="number").columns)
    for column in numeric_columns:
        median = df[column].median()
        if pd.notna(median):
            df[column] = df[column].fillna(median)
    for column in df.columns.difference(numeric_columns):
        mode = df[column].mode(dropna=True)
        if not mode.empty:
            df[column] = df[column].fillna(mode.iloc[0])
    return df


def save_chart(path: Path) -> None:
    plt.tight_layout()
    plt.savefig(path, dpi=160, bbox_inches="tight")
    plt.close()


def make_charts(df: pd.DataFrame, out_dir: Path) -> list[Path]:
    sns.set_theme(style="whitegrid")
    numeric = list(df.select_dtypes(include="number").columns)
    categorical = list(df.select_dtypes(exclude="number").columns)
    made: list[Path] = []

    # 1. Score distributions (or numeric distributions when score names differ).
    score_cols = [c for c in numeric if any(k in c for k in ("score", "grade", "mark", "exam"))]
    selected = (score_cols or numeric)[:6]
    plt.figure(figsize=(9, 5))
    if selected:
        for col in selected:
            sns.histplot(df[col].dropna(), kde=True, label=col, element="step", stat="density", fill=False)
        plt.legend()
        plt.title("Student Score Distributions" if score_cols else "Numeric Feature Distributions")
        plt.xlabel("Value")
    else:
        sns.countplot(x=df[categorical[0]])
        plt.title(f"Counts by {categorical[0]}")
        plt.xticks(rotation=30, ha="right")
    path = out_dir / "score_distributions.png"
    save_chart(path); made.append(path)

    # 2. Numeric correlation heatmap; show a clear placeholder if no numeric data.
    plt.figure(figsize=(max(7, len(numeric) * 0.8), max(5, len(numeric) * 0.65)))
    if len(numeric) >= 2:
        sns.heatmap(df[numeric].corr(), annot=len(numeric) <= 10, cmap="vlag", center=0, fmt=".2f")
        plt.title("Feature Correlations")
    else:
        plt.text(.5, .5, "At least two numeric columns are needed for correlations", ha="center", va="center")
        plt.axis("off")
    path = out_dir / "correlation_heatmap.png"
    save_chart(path); made.append(path)

    # 3. Average numeric outcomes by a useful category, or a category count plot.
    group_col = next((c for c in categorical if any(k in c for k in ("gender", "parent", "lunch", "test", "race", "class"))), None)
    group_col = group_col or (categorical[0] if categorical else None)
    outcome = next((c for c in numeric if any(k in c for k in ("score", "grade", "mark", "exam"))), None)
    outcome = outcome or (numeric[0] if numeric else None)
    plt.figure(figsize=(9, 5))
    if group_col and outcome:
        summary = df.groupby(group_col, dropna=False)[outcome].mean().sort_values(ascending=False)
        sns.barplot(x=summary.index.astype(str), y=summary.values, color="#4c78a8")
        plt.ylabel(f"Mean {outcome}")
        plt.xlabel(group_col)
        plt.title(f"Mean {outcome} by {group_col}")
        plt.xticks(rotation=30, ha="right")
    elif group_col:
        sns.countplot(data=df, x=group_col, color="#4c78a8")
        plt.title(f"Student Counts by {group_col}")
        plt.xticks(rotation=30, ha="right")
    else:
        plt.text(.5, .5, "No categorical column available for grouping", ha="center", va="center")
        plt.axis("off")
    path = out_dir / "performance_by_group.png"
    save_chart(path); made.append(path)

    # 4. Relationship between two numeric features, preferring study time and scores.
    x_col = next((c for c in numeric if any(k in c for k in ("study", "hour", "attendance", "absence"))), None)
    x_col = x_col or (numeric[0] if numeric else None)
    y_col = outcome if outcome != x_col else next((c for c in numeric if c != x_col), None)
    plt.figure(figsize=(8, 5))
    if x_col and y_col:
        sns.regplot(data=df, x=x_col, y=y_col, scatter_kws={"alpha": 0.65}, line_kws={"color": "#e45756"})
        plt.title(f"{y_col} vs {x_col}")
    else:
        col = numeric[0] if numeric else (categorical[0] if categorical else None)
        if col:
            sns.countplot(data=df, x=col, color="#72b7b2")
            plt.title(f"Distribution of {col}")
            plt.xticks(rotation=30, ha="right")
        else:
            plt.text(.5, .5, "No columns available to plot", ha="center", va="center")
            plt.axis("off")
    path = out_dir / "feature_relationship.png"
    save_chart(path); made.append(path)
    return made


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", help="Path to the original student performance CSV")
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR), help="Directory for cleaned CSV and PNG charts")
    args = parser.parse_args()

    try:
        input_path = find_input(args.input)
        raw = pd.read_csv(input_path)
        if raw.empty or len(raw.columns) == 0:
            raise ValueError(f"The input CSV has no data: {input_path}")
        cleaned = clean_data(raw)
        out_dir = Path(args.output_dir).expanduser().resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        cleaned_path = out_dir / "cleaned_data.csv"
        cleaned.to_csv(cleaned_path, index=False)
        charts = make_charts(cleaned, out_dir)
        print(f"Read original CSV without modifying it: {input_path}")
        print(f"Saved cleaned data: {cleaned_path}")
        print(f"Saved {len(charts)} charts:")
        for chart in charts:
            print(f"  {chart}")
        return 0
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        print(f"Analysis could not run: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
