# Scout – AI Business Analyst Agent
<!--
**[▶ Try the live app](https://YOUR-APP.streamlit.app)**  ·  Built by [Joshua Meschke](https://www.linkedin.com/in/joshua-meschke/)
-->
Scout is an AI agent that works as a Business Analyst for **The Keepsake**, an online gift retailer. Employees ask business questions in plain English, for example *"What is the profit for Germany?"* or *"What is our return policy?"*. Scout decides where to find the answer: it writes and runs SQL against the sales database, looks up expense data, calculates profit, or uses company documents. It then explains the result in business terms.

---

## The problem

Business teams often have simple data questions but have to wait for an analyst to pull the numbers. Scout lets anyone in the company get answers from the company's own data and documents, without knowing SQL.

## What I built

- **An AI agent that chooses its own tools.** For each question, Scout decides whether to query the database, look up expenses, calculate profit, or answer from general knowledge, and it chains several tools together when one question needs them.
- **Text-to-SQL.** Scout turns plain-English questions into SQLite queries on about 540,000 transaction records. Only read-only `SELECT` queries are allowed, and failed queries are returned to the agent so it can correct them.
- **A multi-step profit workflow.** For a profit question, Scout gets the country's revenue with SQL, gets its expenses from the expense tool, and passes both to a `calculate_profit` tool instead of doing the math itself.
- **Retrieval-Augmented Generation (RAG).** Company policy and strategy documents are split into chunks, embedded with a free local embedding model, and stored in a FAISS vector index. The closest chunks are added to each question so Scout can answer policy and strategy questions and name its source.
- **Guardrails against made-up numbers.** The system prompt requires Scout to base every company figure on tool results and to say so when the data isn't available.
- **A deployed web app** built with Streamlit, with conversation memory. The API key is stored in Streamlit secrets, not in the code.

## Example questions

| Question | How Scout answers it |
|---|---|
| "Which 5 products brought in the most revenue?" | Writes and runs a SQL query on the transaction database |
| "What is the profit for Germany?" | Chains three tools: SQL for revenue → expense lookup → `calculate_profit` |
| "Can customers return personalized items?" | Uses the company policy document (RAG) |
| "What is customer lifetime value?" | Answers from general business knowledge |

## How it works

```mermaid
flowchart LR
    U[User question] --> A[Streamlit app]
    A --> R[Search company documents<br/>FAISS vector store]
    R --> AG[Scout agent<br/>Claude Haiku + system prompt]
    AG -->|needs sales data| SQL[query_transactions<br/>SQLite database]
    AG -->|needs expenses| EXP[get_expense_value<br/>CSV data]
    AG -->|needs profit| PRO[calculate_profit]
    SQL --> AG
    EXP --> AG
    PRO --> AG
    AG --> ANS[Answer in business terms]
```

**Tech stack:** Python · LangChain · Anthropic API (Claude Haiku) · Hugging Face sentence-transformers (`all-MiniLM-L6-v2`, local embeddings) · FAISS · SQLite · pandas · Streamlit

## Design decisions and what I learned

<!-- These are based on real problems from this build. Rewrite each one in your own words before publishing. -->
- **Switching from OpenAI to Claude changed more than the model name.** Anthropic has no embeddings API, so the document index uses a free model that runs locally. Claude also takes the system prompt separately, sometimes returns replies as a list of content blocks, and rejects the `temperature` setting on newer models.
- **Tool descriptions drive behavior.** The `calculate_profit` docstring spells out what Scout must do *before* calling it (get revenue, then expenses). Without that, the agent could skip the tool and subtract on its own.
- **Debugging silent failures.** When the database file was in the wrong place, SQLite quietly created an empty one, and Scout reported "no such table". Printing each tool call, its arguments and its result to the terminal made problems like this easy to trace.
- **Testing for wrong answers, not just crashes.** Scout called a quarter a loss by subtracting a full-period expense figure from one quarter's revenue, and counted cancellation invoices as orders. Both looked like confident, correct answers.

## Limitations and next steps

- **Expenses have no time period.** The expense tool returns one total per country, so profit for a specific quarter or year compares mismatched periods. The expense data and tool need a period column and parameter.
- **Country names must match the data exactly.** The data uses `EIRE`, `RSA` and `USA`, so questions about "Ireland" or "South Africa" can fail. A name-mapping step in the tools would fix this.
- **Cancellations count as orders.** Invoices starting with "C" are cancellations, but the SQL tool's description doesn't say so.
- **Retrieval runs on every question.** The index holds only 3 chunks, so every question receives the same documents, even pure data questions. A next step would be to make document search a tool the agent can choose to call.
- **Tool results aren't kept in memory.** Only the text of past answers is saved, so in follow-up questions Scout can't confirm earlier figures.

---

## Run it locally

```bash
git clone https://github.com/netherjoshua/Scout_Fall26.git
cd Scout_Fall26
pip install -r requirements.txt
```

Add your Anthropic API key to `.streamlit/secrets.toml`:

```toml
ANTHROPIC_API_KEY = "your-key-here"
```

Then run `streamlit run app.py`. The first run downloads the embedding model (about 90 MB).

**Project files:** `app.py` (Streamlit interface) · `Scout_step5.py` (agent, system prompt, RAG retrieval) · `Scout_tools.py` (tools) · `faiss_index/` (prebuilt document vector store) · `tool_files/` (expenses CSV and transaction database)

---

*Built as part of BSAN400 at University of Kansas, Fall 2026. The Keepsake is a fictional company; the data is for educational purposes.*
