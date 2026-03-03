import os
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

from core.schema import ORProblemSchema
from agents.interpreter import extract_problem_schema
from agents.formulator import generate_pyomo_code
from agents.verifier import verify_code

class ORGraphState(TypedDict):
    """
    Represents the state of our multi-agent pipeline.
    """
    problem_description: str
    schema: Optional[ORProblemSchema]
    interpreter_feedback: Optional[str]
    interpreter_success: bool
    interpreter_iteration_count: int
    pyomo_code: Optional[str]
    feedback: Optional[str]
    verification_success: bool
    final_output: Optional[str]
    iteration_count: int

def interpreter_node(state: ORGraphState) -> ORGraphState:
    """Extracts schema from the natural language description."""
    print("--- \033[94mINTERPRETER\033[0m: Extracting Schema ---")
    problem_desc = state["problem_description"]
    feedback = state.get("interpreter_feedback", "")
    
    schema, error = extract_problem_schema(problem_desc, feedback)
    
    current_iterations = state.get("interpreter_iteration_count", 0) + 1
    
    if error:
        # Pydantic parsing failed. Skip verifier and loop automatically.
        return {
            "schema": None,
            "interpreter_success": False,
            "interpreter_feedback": error,
            "interpreter_iteration_count": current_iterations
        }
    
    return {
        "schema": schema,
        "interpreter_iteration_count": current_iterations
    }

def interpreter_verifier_node(state: ORGraphState) -> ORGraphState:
    """Reviews the generated schema for logical correctness."""
    print("--- \033[93mINTERPRETER VERIFIER\033[0m: Checking Logical Schema ---")
    problem_desc = state["problem_description"]
    schema = state["schema"]
    
    # Optional shortcut: If parsing failed, pass through since we already caught it in interpreter_node.
    if schema is None:
        return {}
        
    from agents.interpreter_verifier import verify_extracted_schema
    res = verify_extracted_schema(problem_desc, schema)
    
    return {
        "interpreter_success": res.success,
        "interpreter_feedback": res.feedback,
    }

def interpreter_router(state: ORGraphState) -> str:
    """Determines if the schema is logically sound or needs self-healing."""
    if state.get("interpreter_success", False):
        print(">>> \033[92mSCHEMA LOGIC SUCCESS\033[0m: Verified constraints and variables.")
        return "formulator"
        
    if state.get("interpreter_iteration_count", 0) >= 3:
        print(">>> \033[91mSCHEMA FAILURE\033[0m: Max schema iterations reached, proceeding to formulator anyway.")
        return "formulator"
        
    print(f">>> \033[91mSCHEMA ERROR DETECTED\033[0m: Sending back to Interpreter. Iteration {state.get('interpreter_iteration_count', 0)}")
    print(f"    \033[33mFeedback\033[0m: {state.get('interpreter_feedback', '')}")
    return "interpreter"

def formulator_node(state: ORGraphState) -> ORGraphState:
    """Generates Pyomo code from schema and any feedback."""
    print("--- \033[92mFORMULATOR\033[0m: Generating Pyomo Code ---")
    schema = state["schema"]
    feedback = state.get("feedback", "")
    code = generate_pyomo_code(schema, feedback)
    return {"pyomo_code": code}

def verifier_node(state: ORGraphState) -> ORGraphState:
    """Runs the code and determines if it needs self-healing."""
    print("--- \033[93mVERIFIER\033[0m: Running and Testing Code ---")
    code = state["pyomo_code"]
    res = verify_code(code)
    
    current_iterations = state.get("iteration_count", 0) + 1
    
    return {
        "verification_success": res["success"],
        "final_output": res["output"],
        "feedback": res["feedback"],
        "iteration_count": current_iterations
    }

def verifier_router(state: ORGraphState) -> str:
    """Determines whether to loop back to the formulator or end."""
    if state["verification_success"]:
        print(">>> \033[92mSUCCESS\033[0m: Code execution passed!")
        return "end"
    
    # Cap iterations to avoid infinite loops
    if state["iteration_count"] >= 3:
        print(">>> \033[91mFAILURE\033[0m: Max iterations reached.")
        return "end"
    
    print(f">>> \033[91mERROR DETECTED\033[0m: Sending back to Formulator. Iteration {state['iteration_count']}")
    print(f"    \033[33mFeedback\033[0m: {state.get('feedback', '')}")
    return "formulator"

def build_graph():
    """Builds and compiles the multi-agent langgraph workflow."""
    workflow = StateGraph(ORGraphState)

    # Add Nodes
    workflow.add_node("interpreter", interpreter_node)
    workflow.add_node("interpreter_verifier", interpreter_verifier_node)
    workflow.add_node("formulator", formulator_node)
    workflow.add_node("verifier", verifier_node)

    # Define Edges
    workflow.set_entry_point("interpreter")
    workflow.add_edge("interpreter", "interpreter_verifier")
    
    workflow.add_conditional_edges(
        "interpreter_verifier",
        interpreter_router,
        {
            "formulator": "formulator",
            "interpreter": "interpreter"
        }
    )
    
    workflow.add_edge("formulator", "verifier")
    
    # Conditional edge for self-healing
    workflow.add_conditional_edges(
        "verifier",
        verifier_router,
        {
            "formulator": "formulator",
            "end": END
        }
    )

    return workflow.compile()

if __name__ == "__main__":
    app = build_graph()
    
    test_problem = (
        "A bakery makes 2 types of cakes: vanilla and chocolate. "
        "Vanilla cake requires 2 cups of sugar, 3 eggs, and 1 hour of labor. "
        "Chocolate cake requires 3 cups of sugar, 4 eggs, and 2 hours of labor. "
        "We have 100 cups of sugar, 120 eggs, and 80 hours of labor available. "
        "Vanilla cake yields $20 profit, chocolate yields $30. "
        "Maximize total profit."
    )
    
    initial_state = {
        "problem_description": test_problem,
        "iteration_count": 0
    }
    
    print("Starting pipeline...")
    final_state = app.invoke(initial_state)
    
    print("\n\n======== FINAL RESULT ========")
    print("SUCCESS:", final_state["verification_success"])
    print("OUTPUT:\n", final_state["final_output"])
    if not final_state["verification_success"]:
        print("FEEDBACK:\n", final_state["feedback"])
