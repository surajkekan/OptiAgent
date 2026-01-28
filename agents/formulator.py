from langchain_core.prompts import PromptTemplate
from core.llm import get_llm
from core.schema import ORProblemSchema

FORMULATOR_PROMPT = """You are an expert Operations Research Code Generator.
Your task is to take a structured JSON description of an optimization problem 
and generate executable python code using the Pyomo library.

Make sure the code:
1. Imports pyomo.environ as pyo.
2. Defines a Pyomo ConcreteModel.
3. Defines variables, constraints, and the objective.
4. Uses the 'appsi_highs' solver to solve the model.
5. Prints the status, the optimal objective value, and the optimal values of all decision variables.
6. Is wrapped tightly in a block like ```python ... ```

Here is the structured optimization problem schema:
{schema_json}

If there is previous error feedback from the Verifier, incorporate the fixes:
Feedback:
{feedback}

Return ONLY the python code. Do not provide explanations.
"""

def generate_pyomo_code(schema: ORProblemSchema, feedback: str = "") -> str:
    """
    Generates Pyomo code from the structured schema.
    """
    llm = get_llm(temperature=0.1) # low temp for code generation
    
    prompt = PromptTemplate.from_template(FORMULATOR_PROMPT)
    chain = prompt | llm
    
    schema_json = schema.model_dump_json(indent=2)
    result = chain.invoke({"schema_json": schema_json, "feedback": feedback})
    
    # Extract python code block
    content = result.content
    if "```python" in content:
        code = content.split("```python")[1].split("```")[0].strip()
    elif "```" in content:
        code = content.split("```")[1].split("```")[0].strip()
    else:
        code = content.strip()
        
    return code
