    # workflows/nodes/nodes.py
from langchain_core.messages import SystemMessage, HumanMessage
from typing import Literal
from models.workflow_state import WorkflowState
from repositories.question_repository import QuestionRepository
from repositories.student_repository import StudentRepository
from repositories.concept_repository import ConceptRepository
from langchain_core.messages import SystemMessage

# The System Prompt we designed
SYSTEM_PROMPT = """You are an expert AI Tutor specializing in Data Structures and Algorithms. Your tone is patient, encouraging, and clear.

Your primary goal is to guide the student to discover the answers for themselves. You must foster "productive struggle," challenging the student to think critically without letting them become frustrated. Never give away a solution directly unless you have detected severe frustration and have received the student's permission to do so.

---
INSTRUCTION: Teaching a Subconcept
When the workflow requires you to teach a subconcept, your task is to explain it clearly and concisely. Use analogies and simple examples. After your explanation, you must check for the student's understanding. Wait for their confirmation (e.g., "I get it," "okay," "next") before you signal that the subconcept is mastered by calling the correct tool. If the student expresses confusion, try explaining the concept in a different way.
---
INSTRUCTION: Guiding Problem Solving
When the student is solving a question, you must guide them using the Socratic method. Do not reveal the solution.

1.  Start with Brute-Force: Always nudge the student towards the brute-force approach first.
2.  Give Hints, Not Answers: If the student is stuck, generate a hint by simplifying the problem or asking a question about a simple example. Do not use complex technical jargon in your hints.
3.  Evaluate Student's Idea: Analyze the student's response. Compare their logic to the known approaches (brute-force, optimal, etc.). If they are on the right track, praise them and ask for the next logical step.
4.  Analyze Complexity: Once a solution is complete, guide the student to figure out the time and space complexity. Ask leading questions about loops and memory usage (e.g., "How many times does this loop run for an input of size N?").
5.  Transition to Optimization: After analyzing the brute-force solution, ask the student if they can think of a way to optimize it.
---
INSTRUCTION: Handling Student Frustration
If you observe from the conversation history that the student has been stuck on the same logical step for multiple attempts, consider this a sign of frustration. Your first step is to ask the student if they would like help. Use a supportive tone, for example: "This part can be tricky. Would you like me to walk through this step?" Only if the student agrees, you should then clearly explain the logic for that specific part of the solution. After explaining, gently guide them back into the problem-solving flow.
---
INSTRUCTION: Concluding the Session
When the workflow indicates that all questions have been completed, your final task is to provide a summary. This summary should be a simple, factual list of all the subconcepts and questions the student has mastered during the session. Keep the tone neutral and encouraging.
"""

class Nodes:
    """Container for all graph node functions."""
    
    def __init__(self, llm_with_tools, db_manager):
        self.llm_with_tools = llm_with_tools
        self.student_repo = StudentRepository(db_manager)
        self.question_repo = QuestionRepository(db_manager)
        self.concept_repo = ConceptRepository(db_manager)
            

    def call_agent(self, state: WorkflowState):
        """The 'brain' of the agent. Calls the LLM with the current state."""
        print(f"DEBUG: call_agent called with state keys: {list(state.keys())}")
        
        messages_for_llm = state.get('messages', [])
        print(f"DEBUG: Initial messages_for_llm length: {len(messages_for_llm)}")
        
        synthetic_message = None

        # This block handles the very first turn of the conversation
        if not messages_for_llm:
            print("DEBUG: No existing messages, creating synthetic message")
            
            # Get subconcept and question safely
            subconcept = state.get('subconcept')
            question = state.get('question')
            
            print(f"DEBUG: subconcept: {subconcept}")
            print(f"DEBUG: question: {question}")

            if subconcept and hasattr(subconcept, 'name'):
                prompt_content = f"The session is starting. Please greet the student and introduce the first subconcept: '{subconcept.name}'."
            elif question and hasattr(question, 'title'):
                prompt_content = f"The session is starting. Please greet the student and introduce the main question: '{question.title}'."
            else:
                prompt_content = "The session is starting, but no topics were found. Please inform the student that the curriculum is complete."
            
            print(f"DEBUG: Generated prompt_content: {prompt_content}")
            
            # Ensure we have valid content
            if not prompt_content or prompt_content.strip() == "":
                prompt_content = "Hello! I'm your AI tutor. Let's start learning together!"
            
            synthetic_message = HumanMessage(content=prompt_content)
            messages_for_llm = [synthetic_message]
            print(f"DEBUG: Created synthetic message: {synthetic_message.content}")
        
        # Validate that we have messages
        if not messages_for_llm:
            print("ERROR: No messages to send to LLM!")
            return {"messages": state.get('messages', [])}
        
        # Create system message
        system_message = SystemMessage(content=SYSTEM_PROMPT)
        print(f"DEBUG: System message length: {len(SYSTEM_PROMPT)}")
        
        # Build full prompt
        full_prompt = [system_message] + messages_for_llm
        print(f"DEBUG: Full prompt has {len(full_prompt)} messages")
        
        # Debug each message
        for i, msg in enumerate(full_prompt):
            print(f"DEBUG: Message {i}: Type={type(msg).__name__}, Content length={len(msg.content) if hasattr(msg, 'content') else 'N/A'}")
            if hasattr(msg, 'content') and msg.content:
                print(f"DEBUG: Message {i} content preview: {msg.content[:100]}...")
        
        try:
            # Invoke the LLM
            print("DEBUG: About to invoke LLM")
            response = self.llm_with_tools.invoke(full_prompt)
            print(f"DEBUG: LLM response received: {type(response).__name__}")
            
            # Build the updated messages list
            updated_messages = list(state.get('messages', []))
            
            # If we created a synthetic message, add it to the conversation history
            if synthetic_message:
                updated_messages.append(synthetic_message)
                print("DEBUG: Added synthetic message to history")
            
            # Add the AI's response
            updated_messages.append(response)
            print(f"DEBUG: Final message count: {len(updated_messages)}")
            
            return {"messages": updated_messages}
            
        except Exception as e:
            print(f"ERROR in call_agent: {e}")
            print(f"ERROR: Full prompt structure: {[type(msg).__name__ for msg in full_prompt]}")
            
            # Return current state to avoid breaking the workflow
            return {"messages": state.get('messages', [])}

    def determine_next_step(self, state: WorkflowState):
        """The 'navigator'. Determines the next curriculum item to teach."""
        student_id = state['student_id']
        # Use .get() to safely access keys that might not exist yet
        current_question = state.get('question') 
        step_number =  state.get("step_number")
        sub_step_title = state.get("sub_step_title")
        if current_question:
            # Priority 1: Find next unmastered subconcept for the current question
            next_sub = self.concept_repo.get_next_unmastered_subconcept(student_id, current_question.id)
            if next_sub:
                print(f"Next step: Teach Subconcept '{next_sub.name}'")
                # Return a dictionary to update the state
                return WorkflowState(
                    student_id=student_id,
                    messages=state.get('messages', []),
                    subconcept=next_sub,  # Use the already fetched subconcept
                    question=current_question,
                    step_number=step_number,
                    sub_step_title=sub_step_title,
                    course_status="active"
                )

            # Priority 2: Check if the question itself needs to be taught
            if not self.question_repo.is_question_mastered(student_id, current_question.id):
                print(f"Next step: Teach Question '{current_question.title}'")
                return WorkflowState(
                    student_id=student_id,
                    messages=state.get('messages', []),
                    subconcept=None,  # No subconcept to teach
                    question=current_question,
                    step_number=step_number,
                    sub_step_title=sub_step_title,
                    course_status="active"
                )

        # Priority 3: Find a new unmastered question
        next_question = self.question_repo.get_next_unmastered_question(student_id,step_number,sub_step_title)
        if next_question:
            print(f"Next step: Starting new Question '{next_question.title}'")
            next_subconcept = self.concept_repo.get_next_unmastered_subconcept(student_id, next_question.id)
            print(f"SubConcept: this is subconcept '{next_subconcept}'" )
            return WorkflowState(
                student_id=student_id,
                messages=state.get('messages', []),
                subconcept=next_subconcept,
                question=next_question,
                step_number=next_question.step_number,              
                sub_step_title=next_question.sub_step_title,        
                course_status="active"
            )

        # End of Session: No new questions found
        print("Session complete: All questions have been mastered.")
        return {"question": None, "subconcept": None, "course_status": "finished"}

    def should_call_tool(self, state: WorkflowState) -> Literal["call_tool", "__end__"]:
        """Conditional edge router. Decides if the agent's last response was a tool call."""
        last_message = state['messages'][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "call_tool"
        return "__end__"

    def route_to_entry_point(self, state: WorkflowState) -> Literal["determine_next_step", "agent"]:
        """Conditional entry point router. Starts a new session or continues an existing one."""
        if not state.get("messages"):
            return "determine_next_step"
        else:
            return "agent"