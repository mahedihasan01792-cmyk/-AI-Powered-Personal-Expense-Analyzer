import io
from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="AI-Powered Personal Expense Analyzer",
    page_icon="💰",
    layout="wide",
)

st.title("💰 AI-Powered Personal Expense Analyzer")
st.caption("Track expenses, understand spending patterns, and review your monthly budget.")

CATEGORIES = {
    "Food": [
        "food", "lunch", "dinner", "breakfast", "restaurant",
        "coffee", "snacks", "tea",
    ],
    "Transport": [
        "bus", "taxi", "uber", "rickshaw", "fuel", "transport", "fare",
    ],
    "Shopping": [
        "shopping", "clothes", "dress", "shoes", "bag", "accessories",
    ],
    "Education": [
        "book", "course", "tuition", "university", "education", "stationery",
    ],
    "Entertainment": [
        "movie", "game", "cinema", "subscription", "entertainment",
    ],
    "Health": [
        "medicine", "doctor", "hospital", "health", "pharmacy",
    ],
    "Bills": [
        "electricity", "internet", "water", "mobile", "bill",
    ],
    "Groceries": [
        "grocery", "groceries", "vegetables", "rice", "milk",
    ],
}


def categorize_expense(description: str) -> str:
    """Assign a category using the project's keyword-based rules."""
    text = str(description).lower().strip()
    for category, keywords in CATEGORIES.items():
        if any(keyword in text for keyword in keywords):
            return category
    return "Other"


st.subheader("1. Enter your expenses")
st.write("Edit the sample rows or add your own rows. Use one row for each expense.")

today = date.today().isoformat()
sample_data = pd.DataFrame(
    [
        {"Date": today, "Description": "Lunch", "Amount": 150.0},
        {"Date": today, "Description": "Bus fare", "Amount": 40.0},
        {"Date": today, "Description": "Shopping", "Amount": 500.0},
    ]
)

expense_input = st.data_editor(
    sample_data,
    num_rows="dynamic",
    hide_index=True,
    use_container_width=True,
    column_config={
        "Date": st.column_config.TextColumn(
            "Date (YYYY-MM-DD)",
            help="Enter a date in YYYY-MM-DD format.",
        ),
        "Description": st.column_config.TextColumn("Expense description"),
        "Amount": st.column_config.NumberColumn(
            "Amount (BDT)",
            min_value=0.01,
            step=10.0,
            format="%.2f",
        ),
    },
    key="expense_editor",
)

monthly_budget = st.number_input(
    "2. Monthly budget (BDT)",
    min_value=1.0,
    value=10000.0,
    step=500.0,
    format="%.2f",
)

if st.button("Analyze Expenses", type="primary", use_container_width=True):
    df = expense_input.copy()

    required_columns = {"Date", "Description", "Amount"}
    if not required_columns.issubset(df.columns):
        st.error("The expense table must contain Date, Description, and Amount columns.")
        st.stop()

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Description"] = df["Description"].fillna("").astype(str).str.strip()
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")

    df = df.dropna(subset=["Date", "Amount"])
    df = df[(df["Amount"] > 0) & (df["Description"] != "")].copy()

    if df.empty:
        st.warning("Please enter at least one valid expense with a date, description, and amount greater than zero.")
        st.stop()

    df["Category"] = df["Description"].apply(categorize_expense)
    df = df.sort_values("Date").reset_index(drop=True)

    total_spending = float(df["Amount"].sum())
    category_spending = (
        df.groupby("Category")["Amount"].sum().sort_values(ascending=False)
    )

    days_recorded = max(
        1,
        (df["Date"].max().date() - df["Date"].min().date()).days + 1,
    )
    daily_average = total_spending / days_recorded
    estimated_monthly_spending = daily_average * 30

    optional_expenses = df[df["Category"].isin(["Entertainment", "Shopping"])]
    reducible_total = float(optional_expenses["Amount"].sum())

    mean_amount = float(df["Amount"].mean())
    std_amount = float(df["Amount"].std()) if len(df) > 1 else 0.0
    if pd.isna(std_amount):
        std_amount = 0.0
    unusual_threshold = mean_amount + (2 * std_amount)
    unusual_expenses = df[df["Amount"] > unusual_threshold]

    st.divider()
    st.subheader("3. Expense summary")

    c1, c2, c3 = st.columns(3)
    c1.metric("Total spending", f"৳{total_spending:,.2f}")
    c2.metric("Average per day", f"৳{daily_average:,.2f}")
    c3.metric("Estimated monthly spending", f"৳{estimated_monthly_spending:,.2f}")

    if estimated_monthly_spending > monthly_budget:
        st.error(
            f"Budget alert: estimated monthly spending is "
            f"৳{estimated_monthly_spending - monthly_budget:,.2f} above your budget."
        )
    else:
        st.success(
            f"Estimated spending is within budget. "
            f"Potential remaining budget: ৳{monthly_budget - estimated_monthly_spending:,.2f}."
        )

    st.subheader("4. Categorized expense records")
    display_df = df.copy()
    display_df["Date"] = display_df["Date"].dt.strftime("%Y-%m-%d")
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.subheader("5. Category-wise spending")
    category_table = category_spending.rename("Total (BDT)").to_frame()
    category_table["Percentage"] = (
        category_table["Total (BDT)"] / total_spending * 100
    ).round(2)
    st.dataframe(category_table, use_container_width=True)

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("**Spending by category**")
        st.bar_chart(category_spending)

    with chart_col2:
        st.markdown("**Expense distribution**")
        fig, ax = plt.subplots(figsize=(6, 4))
        category_spending.plot(
            kind="pie",
            autopct="%1.1f%%",
            startangle=90,
            ax=ax,
        )
        ax.set_ylabel("")
        ax.set_title("Expense Distribution")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.subheader("6. Potentially reducible expenses")
    st.caption("Shopping and entertainment are highlighted as categories you may choose to review; this does not mean every such purchase is unnecessary.")
    st.metric("Shopping + entertainment", f"৳{reducible_total:,.2f}")
    if not optional_expenses.empty:
        st.dataframe(
            optional_expenses.assign(
                Date=optional_expenses["Date"].dt.strftime("%Y-%m-%d")
            ),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No shopping or entertainment expenses were found.")

    st.subheader("7. Unusual expense detection")
    st.caption(
        "A record is flagged when its amount is greater than the mean plus "
        "two standard deviations. This is a simple statistical rule, not a diagnosis of fraud."
    )
    if unusual_expenses.empty:
        st.info("No unusually high expenses were detected.")
    else:
        st.warning(f"{len(unusual_expenses)} potentially unusual expense(s) detected.")
        unusual_display = unusual_expenses.copy()
        unusual_display["Date"] = unusual_display["Date"].dt.strftime("%Y-%m-%d")
        st.dataframe(unusual_display, use_container_width=True, hide_index=True)

    st.subheader("8. Download your report")
    report_lines = [
        "AI-POWERED PERSONAL EXPENSE ANALYZER",
        "=" * 45,
        f"Report date: {pd.Timestamp.now()}",
        f"Total expenses: {len(df)}",
        f"Total spending: BDT {total_spending:.2f}",
        f"Average daily spending: BDT {daily_average:.2f}",
        f"Estimated monthly spending: BDT {estimated_monthly_spending:.2f}",
        f"Monthly budget: BDT {monthly_budget:.2f}",
        "",
        "CATEGORY-WISE SPENDING",
    ]
    for category, amount in category_spending.items():
        report_lines.append(f"{category}: BDT {amount:.2f}")

    report_lines.extend(
        [
            "",
            "POTENTIALLY REDUCIBLE EXPENSES",
            f"Shopping and entertainment total: BDT {reducible_total:.2f}",
            "",
            "UNUSUAL EXPENSE DETECTION",
            f"Potentially unusual records: {len(unusual_expenses)}",
        ]
    )

    report_text = "\n".join(report_lines)
    st.download_button(
        "Download text report",
        data=report_text.encode("utf-8"),
        file_name="expense_analysis_report.txt",
        mime="text/plain",
        use_container_width=True,
    )

    csv_data = df.copy()
    csv_data["Date"] = csv_data["Date"].dt.strftime("%Y-%m-%d")
    st.download_button(
        "Download categorized expenses (CSV)",
        data=csv_data.to_csv(index=False).encode("utf-8-sig"),
        file_name="categorized_expenses.csv",
        mime="text/csv",
        use_container_width=True,
    )

st.caption("Note: Expense categorization is keyword-based and unusual-expense detection uses a statistical threshold.")
