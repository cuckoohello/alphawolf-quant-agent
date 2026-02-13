
from langgraph.graph import StateGraph, END
from agents.state import AgentState
from agents.nodes import create_agent, create_supervisor
from agents.prompts import (
    MARKET_DATA_PROMPT,
    QUANT_PROMPT,
    NEWS_PROMPT,
    WRITER_PROMPT
)
from agent_utils import LocalMCPClient, get_mcp_tools
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
import os
import functools
import operator

def agent_node(agent, name, state):
    """
    Executes an agent and returns the final message update.
    """
    result = agent.invoke(state)
    # The prebuilt agent returns the full state. We assume the last message is the response.
    # We explicitly convert it to a list to satisfy the 'operator.add' logic in AgentState.
    # Note: If the agent generated multiple messages (e.g. tool calls), we might miss them if we only take [-1].
    # But for the Supervisor view, the final answer is usually sufficient.
    # To include tool trace, we would need to calculate the difference.
    # For now, we take the last message.
    return {"messages": [result["messages"][-1]]}

def build_graph(mcp_client: LocalMCPClient):
    """
    Constructs the Supervisor-Worker graph.
    """
    # Initialize LLM
    model_name = os.getenv("OPENAI_MODEL_NAME", "gpt-4o")
    base_url = os.getenv("OPENAI_BASE_URL")
    api_key = os.getenv("OPENAI_API_KEY")
    
    llm = ChatOpenAI(
        model=model_name,
        base_url=base_url,
        api_key=api_key
    )

    # 1. Fetch all tools from the local MCP server
    all_tools = mcp_client.get_tools()
    
    # 2. Filter tools for each agent
    # We match by tool name prefixes or exact names
    market_tools = [t for t in all_tools if t.name in ["get_stock_price", "get_stock_history", "get_company_financials"]]
    quant_tools = [t for t in all_tools if t.name in ["calculate_technical_indicators"]]
    news_tools = [t for t in all_tools if t.name in ["search_financial_news", "search_web"]]
    
    # 3. Create Agents
    market_agent = create_agent(llm, market_tools, MARKET_DATA_PROMPT)
    quant_agent = create_agent(llm, quant_tools, QUANT_PROMPT)
    news_agent = create_agent(llm, news_tools, NEWS_PROMPT)
    # Writer has no tools, just context
    writer_agent = create_agent(llm, [], WRITER_PROMPT)
    
    # 4. Create Supervisor
    members = ["MarketDataAnalyst", "QuantAnalyst", "NewsAnalyst", "ReportWriter"]
    supervisor = create_supervisor(llm, members)
    
    # 5. Build StateGraph
    workflow = StateGraph(AgentState)
    
    workflow.add_node("Supervisor", supervisor)
    workflow.add_node("MarketDataAnalyst", functools.partial(agent_node, market_agent, "MarketDataAnalyst"))
    workflow.add_node("QuantAnalyst", functools.partial(agent_node, quant_agent, "QuantAnalyst"))
    workflow.add_node("NewsAnalyst", functools.partial(agent_node, news_agent, "NewsAnalyst"))
    workflow.add_node("ReportWriter", functools.partial(agent_node, writer_agent, "ReportWriter"))
    
    # 6. Add Edges
    # Workers always report back to Supervisor
    for member in members:
        workflow.add_edge(member, "Supervisor")

    # Supervisor Conditional Logic
    conditional_map = {k: k for k in members}
    conditional_map["FINISH"] = END
    
    workflow.add_conditional_edges("Supervisor", lambda x: x["next"], conditional_map)
    
    workflow.set_entry_point("Supervisor")
    
    return workflow.compile()
