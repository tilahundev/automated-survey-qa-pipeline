"""Make the Excel files and the charts."""
import logging

import matplotlib
matplotlib.use("Agg")  # save pictures without opening a window
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import Font, PatternFill

from config import CHARTS, OUTPUTS

log = logging.getLogger("pipeline")
BLUE = "#0072B2"  # stays clear for color-blind readers


def save_excel(path, tabs):
    """Write each table to its own tab with a readable header."""
    with pd.ExcelWriter(path, engine="openpyxl") as book:
        for name, table in tabs.items():
            table.to_excel(book, sheet_name=name, index=False)
            sheet = book.sheets[name]
            sheet.freeze_panes = "A2"
            for cell in sheet[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="1F3864")
            for column in sheet.columns:
                longest = max(len(str(c.value)) for c in column)
                sheet.column_dimensions[column[0].column_letter].width = longest + 3


def data_dictionary(df):
    """One line per column: what it is and what is inside."""
    return pd.DataFrame([{
        "column": col, "type": str(df[col].dtype),
        "missing_pct": round(100 * df[col].isna().mean(), 1),
        "min": str(df[col].min()), "max": str(df[col].max()),
        "unique_values": df[col].nunique()} for col in df.columns])


def bar_chart(table, label, value, title, axis, filename, suffix=""):
    """Sorted sideways bars with the number printed on each one."""
    table = table.sort_values(value)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.barh(table[label], table[value], color=BLUE)
    ax.bar_label(bars, labels=[f"{v:g}{suffix}" for v in table[value]], padding=4)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_xlabel(axis)
    ax.set_xlim(0, table[value].max() * 1.15)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(CHARTS / filename, dpi=150)
    plt.close(fig)


def make_reports(run_id, results, problems):
    CHARTS.mkdir(parents=True, exist_ok=True)
    by_rule = (problems.groupby(["rule_violated", "severity"]).size()
               .reset_index(name="problems").sort_values("problems", ascending=False))

    save_excel(OUTPUTS / "survey_summary.xlsx", {
        "Weighted results": results["weighted"], "Response rates": results["rates"],
        "Satisfaction by agency": results["crosstab"], "Chi-square test": results["test"],
        "Exceptions by rule": by_rule})
    save_excel(OUTPUTS / "data_dictionary.xlsx", {"Data dictionary": data_dictionary(results["clean"])})

    bar_chart(results["rates"], "agency_code", "response_rate_pct",
              "Response rate by agency", "Usable answers per 100 people invited",
              "response_rate.png", "%")
    bar_chart(results["crosstab"], "agency_code", "pct_satisfied",
              "Satisfied employees by agency", "Percent scoring 4 or 5",
              "satisfaction.png", "%")
    bar_chart(by_rule, "rule_violated", "problems",
              "Problems caught by each rule", "Number of problems", "exceptions.png")
    log.info("Run %s reports saved in outputs/", run_id)