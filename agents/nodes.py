
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import create_agent as create_langchain_agent
from langchain_core.output_parsers.openai_functions import JsonOutputFunctionsParser
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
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
    # Use the new create_agent from langchain.agents
    return create_langchain_agent(model=llm, tools=tools, system_prompt=system_prompt)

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
    
    # Define the output structure using Pydantic
    class Router(BaseModel):
        next: str = Field(..., description=f"The next role to act. One of: {options}")
        tasks: List[str] = Field(default_factory=list, description="List of milestone tasks completed in this turn.")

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
        | llm.with_structured_output(Router)
    )
    
    return supervisor_chain

