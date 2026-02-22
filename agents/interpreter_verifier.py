from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field
from core.llm import get_llm
from core.schema import ORProblemSchema

VERIFIER_PROMPT = """You are an expert Operations Research Quality Assurance Agent.
Your job is to read the original natural language problem description and compare it to the extracted JSON schema.

Does the schema capture logically ALL necessary variables, parameters, constraints, and the correct objective?
Are there any missing features or incorrect interpretations?

If the schema is missing anything or interprets the problem incorrectly logically, set success to false and provide feedback.
If it looks perfect and correctly identifies the mathematical components, set success to true.

Problem Description:
{problem_description}

Extracted Schema:
{schema_json}

Review the schema step by step. Output your decision.
"""

class SchemaVerification(BaseModel):
    success: bool = Field(description="True if the schema logically captures the entire problem, False if it missed any constraints or misinterpreted anything.")
    feedback: str = Field(description="If success is False, explicitly list exactly what the Interpreter missed or got wrong so it can fix it.")

def verify_extracted_schema(problem_description: str, schema: ORProblemSchema) -> SchemaVerification:
    """
    Validates if the generated OR schema logically maps to the natural language problem description.
    """
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(SchemaVerification)
    
    prompt = PromptTemplate.from_template(VERIFIER_PROMPT)
    chain = prompt | structured_llm
    
    schema_json = schema.model_dump_json(indent=2)
    
    try:
        result = chain.invoke({
            "problem_description": problem_description,
            "schema_json": schema_json
        })
        return result
    except Exception as e:
        # If the LLM throws an exception here (Pydantic fail), we still loop back.
        return SchemaVerification(success=False, feedback=f"Verifier encountered an error analyzing schema: {str(e)}")

if __name__ == "__main__":
    pass
