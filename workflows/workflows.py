# workflows/learning_workflow.py

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from models.workflow_state import WorkflowState
from tools.tools import create_learning_tools
from workflows.nodes.nodes import Nodes
from core.llm_client import GeminiClient # Or your LLM client
from repositories.student_repository import StudentRepository
from repositories.question_repository import QuestionRepository
from repositories.concept_repository import ConceptRepository

class LearningWorkflow:
    def __init__(self, db_manager):
        # 1. Initialize components
        llm = GeminiClient().get_model() 
        student_repo = StudentRepository(db_manager)
        question_repo = QuestionRepository(db_manager)
        concept_repo = ConceptRepository(db_manager)
        
        # We need the student_id to create tools that can call the DB
        # For now, we assume a single student. In a real app, this would be dynamic.
        student_id = "ashish" 
        tools = create_learning_tools(student_repo, concept_repo, question_repo, student_id)
        
        llm_with_tools = llm.bind_tools(tools)
        
        # 2. Instantiate the nodes class with all dependencies
        self.nodes = Nodes(llm_with_tools=llm_with_tools, db_manager=db_manager)
        
        # 3. Build the graph
        self.graph = self._build_workflow(tools)

    def _build_workflow(self, tools: list) -> StateGraph:
        """Builds and compiles the LangGraph workflow."""
        workflow = StateGraph(WorkflowState)

        # Nodes
        tool_node = ToolNode(tools)
        workflow.add_node("agent", self.nodes.call_agent)
        workflow.add_node("tools", tool_node)
        workflow.add_node("determine_next_step", self.nodes.determine_next_step)

        # Conditional Entry Point
        workflow.set_conditional_entry_point(
            self.nodes.route_to_entry_point,
        )

        # Edges
        workflow.add_conditional_edges(
            "agent",
            self.nodes.should_call_tool,
            {
                "call_tool": "tools",
                "__end__": END
            }
        )
        workflow.add_edge("tools", "determine_next_step")
        workflow.add_edge("determine_next_step", "agent")

        # Compile the graph
        return workflow.compile()

    def run(self, state: WorkflowState):
        """Public method to run the graph."""
        return self.graph.invoke(state)