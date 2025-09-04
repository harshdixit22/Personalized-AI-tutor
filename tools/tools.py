# tools/tools.py

from langchain_core.tools import tool
from repositories.student_repository import StudentRepository
from repositories.concept_repository import ConceptRepository
from repositories.question_repository import QuestionRepository

def create_learning_tools(student_repo: StudentRepository, concept_repo: ConceptRepository, question_repo: QuestionRepository, student_id: str):
    """Factory function to create tools with necessary context."""

    @tool
    def mark_subconcept_as_mastered(subconcept_id: str):
        """Use this tool to mark a specific subconcept as 'mastered' by the student in the database."""
        student_repo.mark_subconcepts_as_mastered(student_id, subconcept_id)
        return f"Successfully marked subconcept {subconcept_id} as mastered."

    @tool
    def mark_question_as_mastered(question_id: str):
        """Use this tool to mark a specific question as 'mastered' by the student in the database."""
        student_repo.mark_question_as_mastered(student_id, question_id)
        return f"Successfully marked question {question_id} as mastered."
    
    # You can add more tools here later, like 'mark_as_pending'
    
    return [mark_subconcept_as_mastered, mark_question_as_mastered]