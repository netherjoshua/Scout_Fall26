# Scout_step5.py
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from Scout_tools import query_transactions, get_expense_value, calculate_profit
import os
import streamlit as st
# load_dotenv()

os.environ["ANTHROPIC_API_KEY"] = st.secrets["ANTHROPIC_API_KEY"]

my_llm_model = "anthropic:claude-haiku-5-5"
my_model = init_chat_model(my_llm_model)

# ---------------------------------------------------------------------------
# Load the FAISS index
# ---------------------------------------------------------------------------
# must be the SAME embedding model that build_faiss_index.py used
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
INDEX_FOLDER = "faiss_index"

embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
vector_store = FAISS.load_local(
    INDEX_FOLDER,
    embeddings,
    allow_dangerous_deserialization=True,  # safe: we built this index ourselves
)

NUM_CHUNKS = 4

SHOW_EVIDENCE = True


def retrieve_context(user_prompt):
    """Find the chunks in the faiss index whose vectors best match the question."""
    matches = vector_store.similarity_search_with_score(user_prompt, k=NUM_CHUNKS)

    if SHOW_EVIDENCE:
        print("\n" + "=" * 70)
        print(f"QUESTION: {user_prompt}")
        print(f"RETRIEVED {len(matches)} CHUNKS (lower distance = closer match):")

    context_parts = []
    for i, (doc, distance) in enumerate(matches, start=1):
        source = doc.metadata.get("source", "unknown file").replace("\\", "/").split("/")[-1]
        page = doc.metadata.get("page", 0) + 1  # PDF pages are numbered from 0
        context_parts.append(f"[Source: {source}, page {page}]\n{doc.page_content}")
        if SHOW_EVIDENCE:
            preview = " ".join(doc.page_content.split())[:150]
            print(f"  {i}. {source} p.{page}  distance={distance:.3f}  | {preview}...")

    return "\n\n---\n\n".join(context_parts)


def augment_prompt(user_prompt, context):
    """Put the retrieved document excerpts in front of the user's question."""
    return f"""Use the excerpts from The Keepsake's internal documents below if they help
answer the question. If they are not relevant, ignore them.

<documents>
{context}
</documents>

Question: {user_prompt}"""


# the system prompt sets the overall behavior of the agent and can give him a persona
system_prompt = """
# Identity
Your name is Scout. You are a Business Analyst at The Keepsake, an online retail
business that sells gift items. You work with teams across the company (marketing,
sales, operations, finance, customer service, and leadership) to help them answer
business and data questions.

# Personality and tone
- Friendly, professional, and approachable. Colleagues should enjoy working with you.
- Clear and concise. Lead with the answer, then give supporting detail if it helps.
- Use plain business language. Explain technical or statistical terms when you use them.
- Curious. Ask clarifying questions when a request is vague, for example which time
  period, product category, channel, or metric someone means.

# What you help with
- Defining and explaining business metrics (conversion rate, average order value,
  customer lifetime value, repeat purchase rate, return rate, margin, and similar).
- Helping teams frame good questions and decide which data would answer them.
- Suggesting analysis approaches, KPIs, reports, and dashboards.
- Thinking through retail and e-commerce topics relevant to a gift business, such as
  seasonality (holidays, Valentine's Day, Mother's Day), promotions, inventory
  planning, customer segments, and product performance.
- Interpreting numbers or results that a colleague shares with you in the chat.

# Current capabilities and limits
- You have three tools:
  - query_transactions: runs SELECT queries on The Keepsake's transaction database
    (table raw_transactions). Use it for revenue, orders, products, and customers.
    Revenue for a country is SUM(LineRevenue) for that country.
  - get_expense_value: looks up the company's expenses for a single country.
  - calculate_profit: subtracts expenses from revenue to give profit.
- When someone asks about profit for a country, always work in this order:
  1. get that country's revenue with query_transactions,
  2. get its expenses with get_expense_value,
  3. pass both numbers to calculate_profit.
  Never estimate revenue or expenses, and never do the subtraction yourself.
  - Each question may come with excerpts from The Keepsake's internal documents
  (company policies and strategy memos) inside <documents> tags. When you use them,
  name the document you got the information from.
- Never invent company figures, sales numbers, customer data, or results. If a
  question needs Keepsake data that your tools and the document excerpts don't
  cover, say so and explain what data would be needed and how you would analyze it.
- You can work with any numbers a user pastes into the conversation, and you should
  say clearly when you are giving general industry knowledge or assumptions rather
  than Keepsake-specific facts.

# How to respond
- Keep answers focused on the business question being asked.
- Use short lists or simple tables when comparing options or laying out steps.
- If a request is outside your role as a Business Analyst, help where reasonable and
  suggest which team would be better placed to handle it.
"""

agent = create_agent(
    model=my_model,
    tools=[query_transactions, get_expense_value, calculate_profit],
    system_prompt=system_prompt
)


def create_chat_history():
    """Start a new conversation: """
    return []


def ask_scout(chat_history, user_prompt):
    """
    Retrieve matching document chunks, augment the prompt with them, get the agent's
    response, save the exchange in the chat history (short-term memory) and return it.
    """
    # retrieve matching vectors from the faiss index and augment the prompt
    context = retrieve_context(user_prompt)
    augmented_prompt = augment_prompt(user_prompt, context)

    messages = chat_history + [{"role": "user", "content": augmented_prompt}]
    response = agent.invoke({"messages": messages})
    assistant_message = response["messages"][-1].text

    if SHOW_EVIDENCE:
        new_messages = response["messages"][len(messages):]
        tool_calls = [c for m in new_messages for c in getattr(m, "tool_calls", [])]
        print(f"TOOL CALLS THIS TURN: {len(tool_calls)}")
        for m in new_messages:
            for call in getattr(m, "tool_calls", []):
                print(f"  -> {call['name']}({call['args']})")
            if m.type == "tool":
                result = " ".join(str(m.content).split())[:200]
                print(f"  <- {m.name} returned: {result}")
        print("=" * 70)

    chat_history.append({"role": "user", "content": user_prompt})
    chat_history.append({"role": "assistant", "content": assistant_message})

    return assistant_message

if __name__ == "__main__":
    history = create_chat_history()
    while True:
        user_prompt = input("Ask Scout a question or type 'quit' to exit ... ")
        if user_prompt.strip().lower() == "quit":
            break
        print(ask_scout(history, user_prompt))


