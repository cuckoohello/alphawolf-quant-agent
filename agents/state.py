
from typing import Annotated, Sequence, TypedDict, Union, List
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    # The 'messages' key is a list of messages, using operator.add to append new messages.
    messages: Annotated[Sequence[BaseMessage], operator.add]
    # The 'next' key tracks which agent should act next.
    next: str
