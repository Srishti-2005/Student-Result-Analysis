import argparse
import pandas as pd
import matplotlib.pyplot as plt

try:
    import plotly.graph_objects as go
    import plotly.io as pio
except ImportError:
    go = None
    pio = None


def load_grades(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    if 'StudentID' not in df.columns or 'Name' not in df.columns:
        raise ValueError("CSV must contain at least 'StudentID' and 'Name' columns")
    return df


def infer_subjects(df: pd.DataFrame, subjects_arg: str | None) -> list[str]:
    if subjects_arg:
        subjects = [s.strip() for s in subjects_arg.split(',') if s.strip()]
        missing = [s for s in subjects if s not in df.columns]
        if missing:
            raise ValueError(f"Subject columns not found in CSV: {missing}")
        return subjects

    ignore = {'StudentID', 'Name', 'School', 'Section', 'Class'}
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    subjects = [c for c in numeric_cols if c not in ignore]
    if not subjects:
        raise ValueError('No numeric subject columns detected; please provide --subjects')
    return subjects


def apply_filters(df: pd.DataFrame, filters_arg: str | None) -> pd.DataFrame:
    if not filters_arg:
        return df

    for pair in filters_arg.split(','):
        if '=' not in pair:
            raise ValueError(f"Invalid filter format '{pair}', expected key=value")
        key, value = [x.strip() for x in pair.split('=', 1)]
        if key not in df.columns:
            raise ValueError(f"Filter column '{key}' not found in data")
        df = df[df[key].astype(str) == value]
    return df


def grade_from_avg(avg: float) -> str:
    if avg >= 90:
        return 'A+'
    if avg >= 80:
        return 'A'
    if avg >= 70:
        return 'B'
    if avg >= 60:
        return 'C'
    if avg >= 50:
        return 'D'
    return 'F'


def compute_metrics(df: pd.DataFrame, subjects: list[str], pass_threshold: float) -> pd.DataFrame:
    df = df.copy()
    df['Total'] = df[subjects].sum(axis=1)
    df['Average'] = (df['Total'] / len(subjects)).round(2)
    df['Grade'] = df['Average'].apply(grade_from_avg)
    df['Result'] = df[subjects].apply(lambda row: 'Pass' if (row >= pass_threshold).all() else 'Fail', axis=1)
    return df


def subject_stats(df: pd.DataFrame, subjects: list[str]) -> pd.DataFrame:
    stats = df[subjects].agg(['mean', 'std', 'min', 'max']).T
    stats = stats.rename(columns={'mean': 'Mean', 'std': 'StdDev', 'min': 'Min', 'max': 'Max'})
    return stats.round(2)


def summary(df: pd.DataFrame, subjects: list[str]):
    print('\n===== Overall Summary =====')
    print(f'Total students: {len(df)}')
    print('Grade counts:')
    print(df['Grade'].value_counts().sort_index())
    print('\nResult counts:')
    print(df['Result'].value_counts())
    print('\nClass average: {:.2f}'.format(df['Average'].mean()))

    print('\nSubject stats:')
    print(subject_stats(df, subjects))


def top_students(df: pd.DataFrame, n=5):
    print(f'\nTop {n} students by average:')
    cols = ['StudentID', 'Name', 'Average', 'Total', 'Grade', 'Result']
    print(df.sort_values(['Average', 'Total'], ascending=False).head(n)[cols].to_string(index=False))


def failing_students(df: pd.DataFrame):
    fail = df[df['Result'] == 'Fail']
    if fail.empty:
        print('\nNo failing students.')
        return
    print('\nFailing students:')
    print(fail[['StudentID', 'Name', 'Average', 'Total', 'Grade', 'Result']].to_string(index=False))


def plot_matplotlib(df: pd.DataFrame, out_prefix='student_analysis'):
    grade_counts = df['Grade'].value_counts().sort_index()
    result_counts = df['Result'].value_counts()

    plt.figure(figsize=(8, 5))
    grade_counts.plot(kind='bar', color='royalblue')
    plt.title('Grade Distribution')
    plt.xlabel('Grade')
    plt.ylabel('Number of Students')
    plt.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    plt.savefig(f'{out_prefix}_grade_distribution.png')
    plt.close()

    plt.figure(figsize=(6, 4))
    result_counts.plot(kind='pie', autopct='%1.1f%%', startangle=90, colors=['seagreen', 'salmon'])
    plt.title('Pass/Fail Ratio')
    plt.ylabel('')
    plt.tight_layout()
    plt.savefig(f'{out_prefix}_pass_fail_ratio.png')
    plt.close()

    print(f'\nSaved charts: {out_prefix}_grade_distribution.png, {out_prefix}_pass_fail_ratio.png')


def add_student_interactive(csv_path: str, subjects: list[str]) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    print('\n=== Add Student Details ===')

    student = {}
    student['StudentID'] = input('StudentID: ').strip()
    student['Name'] = input('Name: ').strip()

    for optional in ['School', 'Section', 'Class']:
        if optional in df.columns:
            student[optional] = input(f'{optional} (optional): ').strip() or None

    for subject in subjects:
        while True:
            value = input(f'{subject} score: ').strip()
            try:
                student[subject] = float(value)
                break
            except ValueError:
                print('Invalid numeric score, try again.')

    extra_cols = [c for c in df.columns if c not in ['StudentID', 'Name'] + subjects + ['School', 'Section', 'Class']]
    for c in extra_cols:
        student[c] = input(f'{c} (optional): ').strip() or None

    new_row = pd.DataFrame([student])
    for col in df.columns:
        if col not in new_row.columns:
            new_row[col] = None

    new_row = new_row[df.columns]
    df = pd.concat([df, new_row], ignore_index=True)
    df.to_csv(csv_path, index=False)

    print(f'Added new student and saved to {csv_path}')
    return df


def dashboard_plotly(df: pd.DataFrame, subjects: list[str], out_html='student_dashboard.html'):
    if go is None or pio is None:
        raise ImportError('plotly is required for HTML dashboard; install with pip install plotly')

    grade_counts = df['Grade'].value_counts().sort_index()
    result_counts = df['Result'].value_counts()

    fig = go.Figure()
    fig.add_trace(go.Bar(x=grade_counts.index, y=grade_counts.values, marker_color='royalblue', name='Grade Count'))
    fig.update_layout(title='Grade Distribution', xaxis_title='Grade', yaxis_title='Number of Students')

    fig2 = go.Figure()
    fig2.add_trace(go.Pie(labels=result_counts.index, values=result_counts.values, hole=0.35,
                         marker_colors=['seagreen', 'salmon']))
    fig2.update_layout(title='Pass/Fail Ratio')

    boxfig = go.Figure()
    for subj in subjects:
        boxfig.add_trace(go.Box(y=df[subj], name=subj))
    boxfig.update_layout(title='Subject Score Distribution', yaxis_title='Score')

    stats = subject_stats(df, subjects).reset_index().rename(columns={'index': 'Subject'})
    table = go.Figure(data=[go.Table(
        header=dict(values=['Subject', 'Mean', 'StdDev', 'Min', 'Max'], fill_color='paleturquoise', align='left'),
        cells=dict(values=[stats[k] for k in ['Subject', 'Mean', 'StdDev', 'Min', 'Max']], fill_color='lavender', align='left'))])
    table.update_layout(title='Subject Aggregate Stats')

    with open(out_html, 'w', encoding='utf-8') as f:
        f.write('<html><head><meta charset="utf-8" /><title>Student Dashboard</title></head><body>')
        f.write('<h1>Student Result Dashboard</h1>')
        f.write('<h2>Summary</h2>')
        f.write('<p>Total students: %d</p>' % len(df))
        f.write('<p>Class average: %.2f</p>' % df['Average'].mean())
        f.write(pio.to_html(fig, include_plotlyjs='cdn', full_html=False))
        f.write(pio.to_html(fig2, include_plotlyjs=False, full_html=False))
        f.write(pio.to_html(boxfig, include_plotlyjs=False, full_html=False))
        f.write(pio.to_html(table, include_plotlyjs=False, full_html=False))
        f.write('</body></html>')

    print(f'\nSaved dashboard: {out_html}')


def group_aggregates(df: pd.DataFrame, group_by: list[str], subjects: list[str]) -> pd.DataFrame:
    missing = [c for c in group_by if c not in df.columns]
    if missing:
        raise ValueError(f"Group-by column(s) not found in data: {missing}")
    group_df = df.groupby(group_by).agg(
        StudentCount=('StudentID', 'count'),
        Average=('Average', 'mean'),
        Total=('Total', 'mean')
    )
    subj_agg = df.groupby(group_by)[subjects].agg(['mean', 'std', 'min', 'max'])
    subj_agg.columns = ['_'.join([subj, stat]).strip() for subj, stat in subj_agg.columns]
    result_df = pd.concat([group_df, subj_agg], axis=1).reset_index()
    return result_df.round(2)


def pivot_metrics(df: pd.DataFrame, pivot_column: str) -> pd.DataFrame:
    if pivot_column not in df.columns:
        raise ValueError(f"Pivot column '{pivot_column}' not found in data")
    pivot_df = pd.pivot_table(df, values=['Average', 'Total'], index=pivot_column, columns='Grade', aggfunc='count', fill_value=0)
    pivot_df.columns = ['_'.join([str(c) for c in col if c]) for col in pivot_df.columns]
    return pivot_df.reset_index()


def write_reports(df: pd.DataFrame, report_format: str, prefix: str):
    formats = [item.strip().lower() for item in report_format.split(',') if item.strip()]
    if 'csv' in formats:
        path = f'{prefix}.csv'
        df.to_csv(path, index=False)
        print(f'Saved report CSV: {path}')
    if 'json' in formats:
        path = f'{prefix}.json'
        df.to_json(path, orient='records', lines=True)
        print(f'Saved report JSON: {path}')
    if 'html' in formats:
        path = f'{prefix}.html'
        with open(path, 'w', encoding='utf-8') as f:
            f.write('<html><head><meta charset="utf-8" /><title>Student Report</title></head><body>')
            f.write('<h1>Student Report</h1>')
            f.write(df.to_html(index=False, classes='dataframe', border=0, na_rep=''))
            f.write('</body></html>')
        print(f'Saved report HTML: {path}')


def main():
    parser = argparse.ArgumentParser(description='Student Result Analysis')
    parser.add_argument('csv', help='Input file path (CSV)')
    parser.add_argument('--top', type=int, default=5, help='Show top N students')
    parser.add_argument('--plot', action='store_true', help='Generate and save matplotlib plots (PNG)')
    parser.add_argument('--save', help='Save processed results to CSV path')
    parser.add_argument('--subjects', help='Comma-separated list of subject columns (optional)')
    parser.add_argument('--filter', help='Filter rows by key=value pairs separated by comma, e.g. School=ABC,Section=A')
    parser.add_argument('--pass-threshold', type=float, default=40.0, help='Passing score threshold per subject')
    parser.add_argument('--dashboard', help='Produce Plotly HTML dashboard output path')
    parser.add_argument('--add-student', action='store_true', help='Interactively add one student record to CSV before analysis')
    parser.add_argument('--report-format', help='Comma-separated report formats (csv,json,html)')
    parser.add_argument('--report-prefix', default='student_report', help='Prefix for report output files (without extension)')
    parser.add_argument('--group-by', help='Columns to group by for aggregation, comma-separated, e.g. School,Class')
    parser.add_argument('--pivot', help='Column to pivot by for count of grades (e.g. School or Class)')
    args = parser.parse_args()

    df = load_grades(args.csv)

    if args.add_student:
        subjects = infer_subjects(df, args.subjects)
        df = add_student_interactive(args.csv, subjects)

    df = apply_filters(df, args.filter)
    if df.empty:
        print('No student records match provided filters.')
        return

    subjects = infer_subjects(df, args.subjects)
    df = compute_metrics(df, subjects, args.pass_threshold)

    summary(df, subjects)
    top_students(df, args.top)
    failing_students(df)

    if args.group_by:
        group_by_cols = [c.strip() for c in args.group_by.split(',') if c.strip()]
        grouped = group_aggregates(df, group_by_cols, subjects)
        print('\n===== Group Aggregation =====')
        print(grouped.to_string(index=False))
        if args.report_format and 'csv' in args.report_format.lower():
            grouped.to_csv(f'{args.report_prefix}_grouped.csv', index=False)
            print(f'Saved grouped aggregate CSV: {args.report_prefix}_grouped.csv')

    if args.pivot:
        pivoted = pivot_metrics(df, args.pivot.strip())
        print('\n===== Pivot Table =====')
        print(pivoted.to_string(index=False))
        if args.report_format and 'csv' in args.report_format.lower():
            pivoted.to_csv(f'{args.report_prefix}_pivot.csv', index=False)
            print(f'Saved pivot CSV: {args.report_prefix}_pivot.csv')

    if args.save:
        df.to_csv(args.save, index=False)
        print(f'\nSaved results to {args.save}')

    if args.report_format:
        write_reports(df, args.report_format, args.report_prefix)

    if args.plot:
        plot_matplotlib(df)

    if args.dashboard:
        dashboard_plotly(df, subjects, out_html=args.dashboard)

    print('\nDetailed table in memory (use pandas to save):')
    print(df.head(10).to_string(index=False))


if __name__ == '__main__':
    main()
