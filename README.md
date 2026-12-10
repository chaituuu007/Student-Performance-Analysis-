# Student Performance Analysis

![Student Performance Analysis  project overview](https://raw.githubusercontent.com/chaituuu007/Student-Performance-Analysis-/main/assets/project-overview.svg)
A Python data-analysis project that cleans a student records CSV, summarizes academic and attendance measures, and generates exploratory visualizations. The original CSV is kept unchanged; generated files are saved in the outputs folder.

## Project goals

- Clean missing, duplicate and inconsistent values.
- Summarize student scores and attendance.
- Explore numeric distributions, correlations and group averages.
- Save a cleaned dataset and charts for review.

## Dataset

The repository includes students.csv. The current dataset contains 100 records and 8 columns: Student_ID, Name, Gender, Age, Math, Science, English and Attendance. The dataset is used for demonstration and learning; findings should not be generalized to a wider student population.

## Tools

- Python 3.10+
- pandas
- Matplotlib
- Seaborn

## Data preparation

The script standardizes column names, removes duplicate rows, trims text values, converts numeric-looking columns and fills missing numeric values with their median and categorical values with their mode. It writes the cleaned data to outputs/cleaned_data.csv and does not overwrite the source CSV.

## Run locally

From the repository root:

    python -m venv .venv

Activate the environment on Windows:

    .venv\Scripts\Activate.ps1

On macOS/Linux:

    source .venv/bin/activate

Install dependencies and run:

    python -m pip install -r requirements.txt
    python analysis.py

To choose an input file or output folder:

    python analysis.py --input students.csv --output-dir outputs

## Outputs

The script creates:

- outputs/cleaned_data.csv
- outputs/score_distributions.png
- outputs/correlation_heatmap.png
- outputs/performance_by_group.png
- outputs/feature_relationship.png

## Project structure

    Student-Performance-Analysis-/
    ├── analysis.py
    ├── students.csv
    ├── requirements.txt
    └── outputs/                 # Generated when the script runs

## Notes

This is an exploratory portfolio project. Group averages and correlations describe this dataset only; they do not establish causation. Run the script with the included data to regenerate the outputs.
