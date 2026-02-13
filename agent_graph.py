
from langgraph.graph import StateGraph, END
from agents.state import AgentState
from agents.nodes import create_agent, create_supervisor
from agents.prompts import (
    MARKET_DATA_PROMPT,
    QUANT_PROMPT,
    NEWS_PROMPT,
    WRITER_PROMPT
)
from agent_utils import LocalMCPClient
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
import os
import functools
import operator
import time
import sys

class StreamingDebugCallbackHandler(BaseCallbackHandler):
    def on_llm_start(self, serialized, prompts, **kwargs):
        # Print the prompt to show what is being sent to the LLM
        print(f"\n[OpenAI Request]: {prompts[0]}")
        sys.stdout.write("[Response]: ")
        sys.stdout.flush()

    def on_llm_new_token(self, token: str, **kwargs) -> None:
        sys.stdout.write(token)
        sys.stdout.flush()

def agent_node(agent, name, state):
    """
    Executes an agent and returns the final message update.
    """
    print(f"\n💬 {name} is thinking...")
    result = agent.invoke(state)
    
    # The supervisor returns a Router object (Pydantic), workers return a dict
    if hasattr(result, "next"):
        return {
            "next": result.next,
            "tasks": getattr(result, "tasks", [])
        }
    
    # Workers return the full state with messages
    return {"messages": [result["messages"][-1]]}

def build_graph(mcp_client: LocalMCPClient, review_mode: bool = True):
    """
    Constructs the Supervisor-Worker graph.
    """
    # ... (llm and tool initialization remains the same)
    model_name = os.getenv("OPENAI_MODEL_NAME", "gpt-4o")
    base_url = os.getenv("OPENAI_BASE_URL")
    api_key = os.getenv("OPENAI_API_KEY")
    
    llm = ChatOpenAI(
        model=model_name,
        base_url=base_url,
        api_key=api_key,
        request_timeout=60,
        streaming=True,
        callbacks=[StreamingDebugCallbackHandler()]
    )

    all_tools = mcp_client.get_tools()
    market_tools = [t for t in all_tools if t.name in ["get_stock_price", "get_stock_history", "get_company_financials"]]
    quant_tools = [t for t in all_tools if t.name in ["calculate_technical_indicators"]]
    news_tools = [t for t in all_tools if t.name in ["search_financial_news", "search_web"]]
    
    market_agent = create_agent(llm, market_tools, MARKET_DATA_PROMPT)
    quant_agent = create_agent(llm, quant_tools, QUANT_PROMPT)
    news_agent = create_agent(llm, news_tools, NEWS_PROMPT)
    writer_agent = create_agent(llm, [], WRITER_PROMPT)
    
    members = ["MarketDataAnalyst", "QuantAnalyst", "NewsAnalyst", "ReportWriter"]
    supervisor = create_supervisor(llm, members)
    
    workflow = StateGraph(AgentState)
    
    workflow.add_node("Supervisor", functools.partial(agent_node, supervisor, "Supervisor"))
    workflow.add_node("MarketDataAnalyst", functools.partial(agent_node, market_agent, "MarketDataAnalyst"))
    workflow.add_node("QuantAnalyst", functools.partial(agent_node, quant_agent, "QuantAnalyst"))
    workflow.add_node("NewsAnalyst", functools.partial(agent_node, news_agent, "NewsAnalyst"))
    workflow.add_node("ReportWriter", functools.partial(agent_node, writer_agent, "ReportWriter"))
    
    # 6. Add Edges
    # Standard workers report back to Supervisor
    for member in ["MarketDataAnalyst", "QuantAnalyst", "NewsAnalyst"]:
        workflow.add_edge(member, "Supervisor")

    # Conditional logic for ReportWriter
    if review_mode:
        # Wolf reviews the report
        workflow.add_edge("ReportWriter", "Supervisor")
    else:
        # Report is final step
        workflow.add_edge("ReportWriter", END)

    # Supervisor Conditional Logic
    conditional_map = {k: k for k in members}
    conditional_map["FINISH"] = END
    
    workflow.add_conditional_edges("Supervisor", lambda x: x["next"], conditional_map)
    
    workflow.set_entry_point("Supervisor")
    
    return workflow.compile()
