import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.agents import create_agent
from langchain_core.tools import tool
import os

if "GROQ_API_KEY" in st.secrets:
    os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]

load_dotenv()
df = pd.read_csv("data/gta_monthly.csv")

@tool
def get_market_stats(months: int = 12) -> str:
    """Return recent GTA average price, sales, and months of inventory."""
    recent = df.tail(months)
    return recent.to_string(index=False)

@tool
def scenario_model(rate_change_bps: int = 0, inventory_change_pct: float = 0.0, months_ahead: int = 6) -> str:
    """Simple what-if model for GTA average price."""
    latest = df.iloc[-1]
    current_price = latest["avg_price"]
    rate_impact = (rate_change_bps / 10) * -0.004 * current_price
    inventory_impact = (inventory_change_pct / 10) * -0.015 * current_price
    trend_impact = 0.002 * current_price * (months_ahead / 6)
    low = current_price + rate_impact + inventory_impact - abs(trend_impact)
    high = current_price + rate_impact + inventory_impact + abs(trend_impact)
    return (
        f"Current avg price: ${current_price:,.0f}\n"
        f"Scenario ({months_ahead} months ahead):\n"
        f"  Rate change: {rate_change_bps:+d} bps\n"
        f"  Inventory change: {inventory_change_pct:+.1f}%\n"
        f"  Estimated price range: ${low:,.0f} – ${high:,.0f}"
    )

model = ChatGroq(model="openai/gpt-oss-20b")
agent = create_agent(
    model=model,
    tools=[get_market_stats, scenario_model],
    system_prompt="You are a GTA housing market analyst. Use the tools and be concise."
)

st.set_page_config(page_title="GTA Market Analyst", page_icon="🏠")
st.title("GTA Market Analyst")
st.caption("Ask questions about the GTA housing market or run simple what-if scenarios.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask about the GTA market..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})
            response = result["messages"][-1].content
            st.markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})