# Autonomous Multi-Agent Pipeline for Natural Language-to-Optimization Modeling

This repository implements an AI workflow that transforms unstructured business narratives directly into executable, mathematically sound Pyomo models using a combination of Large Language Models (LLMs) and Open Source solvers (Highs). 

## Architecture

This system leverages LangGraph to create a feedback loop between three specialized agents:

1. **The Interpreter** (`agents/interpreter.py`): Connects to the LLM (LM Studio / Qwen 2.5 Coder) to extract sets, parameters, variables, and constraints from plain text.
2. **The Formulator** (`agents/formulator.py`): Generates Pyomo code configured to use the `appsi_highs` solver.
3. **The Verifier** (`agents/verifier.py`): Automatically runs the generated Pyomo code to ensure Python syntax is valid and no solver infeasibility errors occur. If errors happen, it triggers a self-correction loop in the Formulator.

## Prerequisites

1. Python 3.10+
2. LM Studio running locally with the **Qwen 2.5 Coder** model loaded. Ensure the local server is running on `http://localhost:1234/v1`.

## Setup

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Running the Pipeline

You can run the pipeline from the command line using `main.py`:

```bash
python3 main.py --problem "A bakery makes 2 types of cakes: vanilla and chocolate. Vanilla cake requires 2 units of sugar and 1 hour of labor. Chocolate cake requires 3 units of sugar and 2 hours of labor. We have 100 units of sugar and 80 hours of labor. Vanilla cake yields $20 profit, chocolate yields $30. Maximize profit."
```

If successful, the prompt returns the final executable Pyomo code and stores it in `output_model.py`.
