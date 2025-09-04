# repositories/question_repository.py
from typing import List, Dict, Any, Optional
import logging

from .base_repository import BaseRepository
from models.question import Question, SolutionApproach
from core.exceptions import QuestionNotFoundError

logger = logging.getLogger(__name__)

class QuestionRepository(BaseRepository):
    """Repository for question-related database operations."""

    def find_unmastered_questions(
        self,
        student_id: str,
        step_number: Optional[int] = None,
        sub_step_title: Optional[str] = None,
        limit: int = 1
    ) -> List[Question]:
        """
        Find unmastered questions for a student, with optional filtering by step number and sub step title.
        """
        base_query = """
        MATCH (q:Question)
        WHERE NOT EXISTS {
            MATCH (s:Student {student_id: $student_id})-[:MASTERED]->(q)
        }
        """
        if step_number is not None:
            base_query += "\nAND q.step_number = $step_number"
        if sub_step_title is not None:
            base_query += "\nAND q.sub_step_title = $sub_step_title"

        base_query += """
        RETURN q.id as id, q.title as title, q.topic as topic,
            q.difficulty as difficulty, q.step_number as step_number,
            q.sub_step_number as sub_step_number, q.sequence_number as sequence_number,
            q.step_title as step_title, q.sub_step_title as sub_step_title
        ORDER BY q.step_number ASC, q.sub_step_number ASC, q.sequence_number ASC
        LIMIT $limit
        """

        parameters = {
            'student_id': student_id,
            'limit': limit,
            'step_number': step_number,
            'sub_step_title': sub_step_title
        }

        logger.info(f"Finding unmastered questions for student {student_id} with step={step_number}, sub_step={sub_step_title}")
        result = self.execute_query(base_query, parameters)

        if result:
            return [self._build_question_from_data(data) for data in result]
        else:
            return None

    def get_next_unmastered_question(self, student_id: str, step_number:Optional[int],sub_step_title:Optional[str]) -> Optional[Question]:
        """Get the next unmastered question for a student.

        Args:
            student_id (str): ID of the student
            step_number(Optional[int]): step number of the question
            sub_step_title(Optional[str]): sub step title of the question

        Returns:
            Question: The next unmastered question or None if not found
        """
        result =  self.find_unmastered_questions(student_id, step_number,sub_step_title,limit=1)
        return result[0]  if result else None

    def find_questions_by_concept_for_student(self, student_id: str, concept_name: str, limit: int = 10) -> List[Question]:
        """
        Find questions related to a specific concept that the student hasn't mastered.
        
        Args:
            student_id: ID of the student
            concept_name: Name of the concept
            limit: Maximum number of questions to return
            
        Returns:
            List of question dictionaries
        """
        query = """
        MATCH (q:Question)
        WHERE (concept_name IN q.standard_concepts OR concept_name IN q.sub_concepts)
        AND NOT EXISTS {
            MATCH (s:Student {student_id: $student_id})-[:MASTERED]->(q)
        }
        RETURN q.id as id, q.title as title, q.content as content,
               q.difficulty as difficulty, q.step_number as step_number,
               q.substep_number as sub_step_number, q.sequence_number as sequence_number,
               q.standard_concepts as standard_concepts, q.sub_concepts as sub_concepts,
               q.solution_approaches as solution_approaches
        ORDER BY q.step_number ASC, q.substep_number ASC, q.sequence_number ASC
        LIMIT $limit
        """
        
        parameters = {
            'student_id': student_id,
            'concept_name': concept_name,
            'limit': limit
        }
        
        logger.info(f"Finding questions for concept '{concept_name}' for student {student_id}")
        results = self.execute_query(query, parameters)
        
        return [self._build_question_from_data(data) for data in results]
    
    def is_question_mastered(self, student_id: str, question_id: str) -> bool:
        """Checks if a student has a MASTERED relationship to a question."""
        query = """
        MATCH (s:Student {student_id: $student_id})-[r:MASTERED]->(q:Question {id: $question_id})
        RETURN r IS NOT NULL AS isMastered
        LIMIT 1
        """
        parameters = {'student_id': student_id, 'question_id': question_id}
        result = self.execute_query(query, parameters)
        
        return result[0]['isMastered'] if result else False
    
    
    def find_question_by_id(self, question_id: str) -> Optional[Question]:
        """
        Find a question by its ID.
        
        Args:
            question_id: ID of the question
            
        Returns:
            Question object if found, None otherwise
        """
        query = """
        MATCH (q:Question {id: $question_id})
        RETURN q.id as id, q.title as title, q.content as content,
               q.difficulty as difficulty, q.step_number as step_number,
               q.substep_number as sub_step_number, q.sequence_number as sequence_number,
               q.standard_concepts as standard_concepts, q.sub_concepts as sub_concepts,
               q.solution_approaches as solution_approaches
        """
        
        results = self.execute_query(query, {'question_id': question_id})
        
        if not results:
            return None
        
        data = results[0]
        return self._build_question_from_data(data)

    def get_all_questions(self, limit: Optional[int] = None) -> List[Question]:
        """
        Get all questions from the database.
        
        Args:
            limit: Optional limit on number of questions to return
            
        Returns:
            List of Question objects
        """
        query = """
        MATCH (q:Question)
        RETURN q.id as id, q.title as title, q.content as content,
               q.difficulty as difficulty, q.step_number as step_number,
               q.substep_number as sub_step_number, q.sequence_number as sequence_number,
               q.standard_concepts as standard_concepts, q.sub_concepts as sub_concepts,
               q.solution_approaches as solution_approaches
        ORDER BY q.step_number ASC, q.substep_number ASC, q.sequence_number ASC
        """
        
        if limit:
            query += f" LIMIT {limit}"
        
        results = self.execute_query(query)
        return [self._build_question_from_data(data) for data in results]

    

    def _build_question_from_data(self, data: Dict[str, Any]) -> Question:
        """
        Build a Question object from database result data.
        
        Args:
            data: Database result dictionary
            
        Returns:
            Question object
        """
        solution_approaches = []
        if data.get('solution_approaches'):
            for approach_data in data['solution_approaches']:
                if isinstance(approach_data, dict):
                    solution_approaches.append(SolutionApproach(
                        name=approach_data.get('name', ''),
                        explanation=approach_data.get('explanation', '')
                    ))
        
        return Question(
            id=data['id'],
            title=data['title'],
            topic=data['topic'],
            difficulty=data['difficulty'],
            step_number=data['step_number'],
            sub_step_number=data['sub_step_number'],
            sequence_number=data['sequence_number'],
            step_title=data.get('step_title', ''),
            sub_step_title=data.get('sub_step_title', ''),
            solution_approaches=solution_approaches,
            standard_concepts=data.get('standard_concepts', []),
            sub_concepts=data.get('sub_concepts', [])
        )
        