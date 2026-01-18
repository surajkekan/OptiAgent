from typing import List, Optional, Literal
from pydantic import BaseModel, Field

class SetDefinition(BaseModel):
    name: str = Field(description="The name of the set (e.g., 'Factories', 'Products')")
    description: str = Field(description="Description of what this set represents")
    index_name: str = Field(description="The index letter or string commonly used for this set (e.g., 'i', 'j')")

class ParameterDefinition(BaseModel):
    name: str = Field(description="Name of the parameter (e.g., 'Costs', 'Demand')")
    description: str = Field(description="What this parameter represents")
    indexed_by: List[str] = Field(description="List of Set names this parameter is indexed by")

class VariableDefinition(BaseModel):
    name: str = Field(description="Name of the decision variable (e.g., 'ProductionQuantity')")
    description: str = Field(description="What this variable represents")
    indexed_by: List[str] = Field(description="List of Set names this variable is indexed by")
    type: Literal["Continuous", "Integer", "Binary"] = Field(description="Type of the variable")
    bounds: Optional[str] = Field(None, description="Bounds if any, e.g., '>= 0'")

class ConstraintDefinition(BaseModel):
    name: str = Field(description="Name of the constraint (e.g., 'SupplyLimit')")
    description: str = Field(description="A plain text description of the constraint logic")
    type: Literal["Hard", "Soft"] = Field(description="Whether the constraint is Hard (must follow) or Soft (penalized)")

class ObjectiveFunction(BaseModel):
    description: str = Field(description="Description of what to optimize")
    sense: Literal["Minimize", "Maximize"] = Field(description="Always Minimize or Maximize")

class ORProblemSchema(BaseModel):
    """
    Structured representation of an Operations Research problem derived from natural language.
    """
    problem_name: str = Field(description="A short name for the problem")
    sets: List[SetDefinition]
    parameters: List[ParameterDefinition]
    variables: List[VariableDefinition]
    constraints: List[ConstraintDefinition]
    objective: ObjectiveFunction
