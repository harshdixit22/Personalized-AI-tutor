# repositories/concept_repository.py
from typing import List, Dict, Any, Optional
import logging

from .base_repository import BaseRepository
from models.concept import Concept, SubConcept
from core.exceptions import ConceptNotFoundError
logger = logging.getLogger(__name__)

class ConceptRepository(BaseRepository):
    """Repository for concept-related database operations."""

    def get_unmastered_subconcepts_by_question(self, student_id: str, question_id: str, limit: int = 10) -> List[SubConcept]:
        """
        Get the List of subconcepts which are unmastered for the student based on their current question

        Args:
            student_id: ID of the student
            question_id: ID of the current question

        Returns:
            List of unmastered SubConcept objects or an empty list if no more subconcepts are available
        """
        query = """
        MATCH (s:Student {student_id: $student_id})
        MATCH (q:Question {id: $question_id})-[:INVOLVES_SUBCONCEPT]->(sc:SubConcept)
        WHERE NOT (s)-[:MASTERED]->(sc)
        RETURN DISTINCT sc
        """
        
        if limit:
            query += " LIMIT $limit"
        parameters = {'student_id': student_id, 'question_id': question_id, 'limit': limit}
        logger.info(f"Getting unmastered subconcepts for student {student_id} and question {question_id}")
        result = self.execute_query(query, parameters)
        
        result = [self._build_subconcept_from_data(data) for data in result]    
        if not result:
            return []
        return result
    
    def get_next_unmastered_subconcept(
        self, 
        student_id: str, 
        question_id: str
    ) -> Optional[Concept]:
        """
        Get the next unmastered concept for a student based on their current question.
        
        Args:
            student_id: ID of the student
            question_id: ID of the current question
            
        Returns:
            Next unmastered Concept object or None if no more concepts are available
        """
        
        result = self.get_unmastered_subconcepts_by_question(student_id, question_id, limit=1)
        
        if result:
            return result[0]
        else:   
            return None

    def _build_subconcept_from_data(self, data: Dict[str, Any]) -> Concept:
        """
        Helper method to build a Concept object from raw database data.
        
        Args:
            data: Dictionary containing concept properties
            
        Returns:
            Concept object
        """
        return SubConcept(
            name=data['sc']['name']
        )