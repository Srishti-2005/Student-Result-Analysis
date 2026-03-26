# Student-Result-Analysis
Analysis of Student Studies and performance and accuracy using data visualization

## Files
- `sample_students.csv`: example data input
- `student_result_analysis.py`: script for metrics and plots

## Usage
1. Install dependencies:

   pip install pandas matplotlib

2. Run analysis:

   python student_result_analysis.py sample_students.csv --top 5 --plot

3. New features:
- `--save output.csv` to write the enriched results with Total/Average/Grade/Result
- `--subjects Math,Science,English,History,Geography` for dynamic subject columns
- `--filter School=ABC,Section=A,Class=10` for row filtering
- `--pass-threshold 40` to set pass threshold
- `--dashboard student_dashboard.html` to export Plotly HTML report
- `--report-format csv,json,html --report-prefix student_report` to generate formatted reports
- `--group-by School,Class` for group aggregation by fields
- `--pivot School` for pivot table by grade counts per grouping

4. Output includes:
- Summary (counts, class average)
- Top N students
- Failing students
- Per-subject stats (mean/stdev/min/max)
- Optional PNG charts:
  - `student_analysis_grade_distribution.png`
  - `student_analysis_pass_fail_ratio.png`
- Optional HTML dashboard:
  - `student_dashboard.html`

