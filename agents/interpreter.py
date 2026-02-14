from langchain_core.prompts import PromptTemplate
from core.llm import get_llm
from core.schema import ORProblemSchema
from typing import Tuple, Optional

INTERPRETER_PROMPT = """You are an expert Operations Research Translator.
Your task is to take a natural language description of an optimization problem, 
and extract the Sets, Parameters, Variables, Constraints, and Objective function.

Distinguish between Hard Constraints (must follow) and Soft Constraints (penalized).
Output a structured JSON representation of the problem.

Problem Description:
{problem_description}

{feedback_section}

Please output the structured JSON according to the schema.
"""

def extract_problem_schema(problem_description: str, feedback: str = "") -> Tuple[Optional[ORProblemSchema], Optional[str]]:
    """
    Extracts structured OR entities from a plain text description.
    Returns (schema, error_message)
    """
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(ORProblemSchema)
    
    feedback_section = ""
    if feedback:
        feedback_section = f"PREVIOUS ERROR / FEEDBACK. Fix the following issues:\n{feedback}\n"

    prompt = PromptTemplate.from_template(INTERPRETER_PROMPT)
    chain = prompt | structured_llm
    
    try:
        result = chain.invoke({
            "problem_description": problem_description,
            "feedback_section": feedback_section
        })
        return result, None
    except Exception as e:
        return None, f"Failed to parse schema. Pydantic Error: {str(e)}"

if __name__ == "__main__":
    # Simple test
    test_desc = "A factory produces basic and luxury chairs. Basic chairs need 2 units of wood and 1 hour of labor. Luxury chairs need 3 units of wood and 2 hours of labor. There are 100 wood units and 50 labor hours available. Basic chair yields $50 profit, luxury yields $100. Maximize profit."
    res = extract_problem_schema(test_desc)
    print(res.json(indent=2))
