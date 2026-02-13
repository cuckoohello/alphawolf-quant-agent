
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langgraph.prebuilt import create_react_agent
from langchain_core.output_parsers.openai_functions import JsonOutputFunctionsParser
from langchain_core.tools import StructuredTool
from typing import List

from agents.state import AgentState
from agents.prompts import (
    SUPERVISOR_PROMPT,
    MARKET_DATA_PROMPT,
    QUANT_PROMPT,
    NEWS_PROMPT,
    WRITER_PROMPT
)

def create_agent(llm, tools: List[StructuredTool], system_prompt: str):
    """
    Creates a standard ReAct agent.
    """
    # LangGraph's create_react_agent is a high-level wrapper that works well.
    # It returns a CompiledGraph, but we can also just use it as a node function if we wrap it.
    # Actually, create_react_agent returns a Runnable that accepts state and returns state update.
    
    return create_react_agent(model=llm, tools=tools, state_modifier=system_prompt)

def create_supervisor(llm, agents: List[str]):
    """
    Creates the supervisor agent which decides the next step.
    """
    system_prompt = (
        SUPERVISOR_PROMPT + 
        "\n\nGiven the conversation above, who should act next?"
        " Or should we FINISH? Select one of: {members}, FINISH."
    ).format(members=", ".join(agents))
    
    options = ["FINISH"] + agents
    
    # We use function calling to force the supervisor to choose a next agent
    function_def = {
        "name": "route",
        "description": "Select the next role.",
        "parameters": {
            "title": "routeSchema",
            "type": "object",
            "properties": {
                "next": {
                    "title": "Next",
                    "anyOf": [
                        {"enum": options}
                    ],
                }
            },
            "required": ["next"],
        },
    }
    
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="messages"),
            (
                "system",
                "Given the conversation above, who should act next? "
                "Or should we FINISH? Select one of: {options}",
            ),
        ]
    ).partial(options=str(options), members=", ".join(agents))
    
    supervisor_chain = (
        prompt
        | llm.bind_functions(functions=[function_def], function_call="route")
        | JsonOutputFunctionsParser()
    )
    
    return supervisor_chain

