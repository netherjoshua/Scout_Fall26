import sqlite3
import pandas as pd
from langchain.tools import tool


@tool
def query_transactions(sql_query: str):
    """
    Use this tool when the user asks questions that require querying transaction data.
    The tool executes a SQLite query on the company database and returns the results.
    The database has one table called raw_transactions with these columns:
    - InvoiceNo (TEXT)
    - StockCode (TEXT)
    - Description (TEXT)
    - Quantity (INTEGER)
    - InvoiceDate (TIMESTAMP)
    - UnitPrice (REAL)
    - CustomerID (REAL)
    - Country (TEXT)
    - LineRevenue (REAL)
    Only SELECT queries are allowed.
    """
    print("The agent is using query_transactions tool")
    print(sql_query)

    if not sql_query.strip().upper().startswith("SELECT"):
        return "Only SELECT queries are allowed."

    conn = sqlite3.connect("tool_files/company.db")
    try:
        df = pd.read_sql_query(sql_query, conn)
        return df.to_string(index=False)
    except Exception as e:
        return f"Query error: {str(e)}"
    finally:
        conn.close()


@tool
def get_expense_value(country: str):
    """
    Use this tool ONLY when the user asks for the expenses of the company for a specific
    country. Do not use this tool if the user is asking about multiple countries.
    """
    print("The agent is using get_expense_value tool")
    data = pd.read_csv("tool_files/The Keepsake Expenses.csv")
    if country not in data['country'].values:
        return f"Invalid country name {country}"
    value = data.loc[data['country'] == country, 'expenses']
    return float(value.iloc[0])


@tool
def calculate_profit(revenue: float, expenses: float) -> float:
    """
    Use this tool whenever the user asks for the profit of a country.
    Profit = revenue - expenses.

    Before calling this tool you MUST already have BOTH numbers for the SAME country:
    1. revenue: the country's total revenue. Get it first with the query_transactions
       tool, i.e SELECT SUM(LineRevenue) FROM raw_transactions WHERE Country = 'Germany'
    2. expenses: the country's expenses. Get it with the get_expense_value tool.

    Never guess or estimate either number, and never do the subtraction yourself:
    always call this tool so the result is exact. Call it once per country.
    """
    print("The agent is using calculate_profit tool")
    return round(revenue - expenses, 2)
