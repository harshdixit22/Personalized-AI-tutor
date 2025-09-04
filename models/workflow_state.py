# models/workflow_state.py
from typing import List, Optional, Literal, TypedDict, Any
from langchain_core.messages import BaseMessage

class WorkflowState(TypedDict):
    """State for the learning workflow."""
    student_id: str
    messages: List[BaseMessage]
    question: Optional[Any]  # Your question model
    subconcept: Optional[Any]  # Your subconcept model
    step_number:Optional[int]
    sub_step_title:Optional[str]
    course_status: Literal["active", "finished"]
    session_start:bool