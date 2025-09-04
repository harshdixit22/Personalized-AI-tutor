# streamlit_app.py

import streamlit as st
import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import logging
from core.database import DatabaseManager
from workflows.workflows import LearningWorkflow
from models.workflow_state import WorkflowState
from langchain_core.messages import HumanMessage, AIMessage
from config.settings import db_config

# --- Initialization ---
st.set_page_config(page_title="AI Tutor for DSA", layout="wide")
st.title("🧠 AI Tutor for DSA")


TOPIC_LIST = {
    "Step 1: Learn the basics": ["Things to know", "Basic constructs (loops, if‑else, arrays)", "Basic maths", "Basic recursion", "Basic hashing"],
    "Step 2: Important Sorting Techniques": ["Selection", "Bubble", "Insertion", "Merge", "Quick"],
    "Step 3: Arrays": ["Easy", "Medium", "Hard"],
    "Step 4: Binary Search": ["1D arrays", "2D arrays", "Search space"],
    "Step 5: Strings": ["Basic", "Medium"],
    "Step 6: Linked List": ["Single", "Doubly", "Medium", "Hard"],
    "Step 7: Recursion": ["Pattern-wise", "Backtracking"],
    "Step 8: Bit Manipulation & Advanced Maths": ["Concepts", "Interview", "Advanced maths"],
    "Step 9: Stack & Queue": ["Basic", "Conversions", "Monotonic", "Implementation"],
    "Step 10: Sliding Window & Two Pointer": ["Medium", "Hard"],
    "Step 11: Heaps": ["Easy", "Medium", "Hard"],
    "Step 12: Greedy": ["Easy", "Medium/Hard"],
    "Step 13: Binary Trees": ["Traversals", "Medium", "Hard"],
    "Step 14: BST": ["Concepts", "Practice"],
    "Step 15: Graphs": ["Concepts", "BFS/DFS", "Topo Sort", "SP Algorithms", "MST/DSU"],
    "Step 16: Dynamic Programming": ["Basic", "1D", "2D/Grids", "Subsequences", "Strings", "Stocks", "LIS", "MCM", "Squares"],
    "Step 17: Tries": ["Concepts", "Problems"],
    "Step 18+: Advanced Strings": ["Hard problems & algos"],
}

@st.cache_resource
def initialize_workflow():
    db_manager = DatabaseManager()
    db_manager.initialize_connection(uri = db_config.uri, username = db_config.username, password = db_config.password)
    return LearningWorkflow(db_manager)

workflow = initialize_workflow()

if "workflow_state" not in st.session_state:
    st.session_state.workflow_state = WorkflowState(
        student_id="ashish",
        messages=[],
        step_number=None,
        sub_step_title=None,
        course_status="active", 
        session_start=False
    )

# --- Debug Info ---
with st.sidebar:
    st.header("Debug Info")
    st.write("Current State:")
    st.json({
        "student_id": st.session_state.workflow_state.get("student_id"),
        "message_count": len(st.session_state.workflow_state.get("messages", [])),
        "course_status": st.session_state.workflow_state.get("course_status"),
        "has_question": bool(st.session_state.workflow_state.get("question")),
        "has_subconcept": bool(st.session_state.workflow_state.get("subconcept")),
        "step_number":st.session_state.workflow_state.get("step_number"),
        "sub_step_title":st.session_state.workflow_state.get("sub_step_title"),
        "session_start":st.session_state.workflow_state.get("session_start")
    })

# --- Initial Run (for the AI's first message) ---

st.markdown("## 🧭 Where do you want to start?")
mode = st.radio("", ["Start from beginning", "Choose topic"])

if mode == "Start from beginning":
    topic = list(TOPIC_LIST.keys())[0]
    subtopic = None
else:
    topic = st.selectbox("Topic", list(TOPIC_LIST.keys()))
    subtopic = st.selectbox("Sub-topic", TOPIC_LIST[topic])

if st.button("🡺 Continue"):
    # Update workflow state
    st.session_state.workflow_state["step_number"] = list(TOPIC_LIST.keys()).index(topic) + 1
    st.session_state.workflow_state["sub_step_title"] = subtopic
    st.session_state.workflow_state["session_start"] = True  

if st.session_state.workflow_state.get("session_start") and not st.session_state.workflow_state["messages"]: 
    with st.spinner("Tutor is preparing your session..."):
        try:
            initial_state = st.session_state.workflow_state
            print(f"DEBUG: Initial state before workflow run: {initial_state}")
            
            result_state = workflow.run(initial_state)
            print(f"DEBUG: Result state after workflow run: {type(result_state)}")
            
            st.session_state.workflow_state = result_state
            st.success("Session initialized successfully!")
            
        except Exception as e:
            st.error(f"Error initializing session: {str(e)}")
            print(f"ERROR in initial run: {e}")
            
            # Provide a fallback message
            from langchain_core.messages import AIMessage
            fallback_message = AIMessage(content="Hello! I'm your AI tutor. There was an issue loading your curriculum, but I'm here to help you learn Data Structures and Algorithms. What would you like to explore today?")
            st.session_state.workflow_state["messages"] = [fallback_message]

# --- Chat History Display ---
for msg in st.session_state.workflow_state.get("messages", []):
    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(msg.content)
    elif isinstance(msg, AIMessage):
        if msg.content:
            with st.chat_message("assistant"):
                st.markdown(msg.content)

# --- Handle User Input ---
if user_input := st.chat_input("What do you want to learn today?"):
    # Add user message to state and display it
    st.session_state.workflow_state["messages"].append(HumanMessage(content=user_input))
    with st.chat_message("user"):
        st.markdown(user_input)
    
    # Run workflow to get AI response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                current_state = st.session_state.workflow_state
                print(f"DEBUG: Current state before user input processing: {current_state}")
                
                result_state = workflow.run(current_state)
                st.session_state.workflow_state = result_state
                
                # Display the latest AI message
                if result_state.get("messages"):
                    ai_response = result_state["messages"][-1]
                    if isinstance(ai_response, AIMessage) and ai_response.content:
                        st.markdown(ai_response.content)
                    else:
                        st.warning("No response content received from AI")
                else:
                    st.error("No messages in result state")
                    
            except Exception as e:
                st.error(f"Error processing your input: {str(e)}")
                print(f"ERROR in user input processing: {e}")

# --- Course Completion Check ---
if st.session_state.workflow_state.get("course_status") == "finished":
    st.balloons()
    st.success("🎉 Congratulations! You've completed all available topics!")