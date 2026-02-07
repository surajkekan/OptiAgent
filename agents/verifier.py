import subprocess
import tempfile
import os

def verify_code(pyomo_code: str) -> dict:
    """
    Saves the generated Pyomo code to a temporary file and runs it.
    Catches any python syntax errors, runtime errors, or solver infeasibility.
    
    Returns:
        dict: {
            "success": bool,
            "output": str, # std out or error traceback
            "feedback": str # extracted feedback to pass to formulator
        }
    """
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(pyomo_code)
        temp_path = f.name
        
    try:
        # Run the code
        result = subprocess.run(
            ["python3", temp_path],
            capture_output=True,
            text=True,
            timeout=30 # 30 seconds timeout
        )
        
        if result.returncode == 0:
            # Check if solver reported optimal vs infeasible from standard output
            # Pyomo solver output depends on how the script is written, usually checking for "optimal" or "infeasible"
            output = result.stdout.lower()
            if "infeasible" in output:
                return {
                    "success": False,
                    "output": result.stdout,
                    "feedback": "The solver returned Infeasible. Please review the constraints for conflicting logic."
                }
            return {
                "success": True,
                "output": result.stdout,
                "feedback": ""
            }
        else:
            # Check if it's specifically a solver infeasibility RuntimeError
            if "RuntimeError: A feasible solution was not found" in result.stderr:
                return {
                    "success": False,
                    "output": result.stderr,
                    "feedback": "The solver could not find a feasible solution for the generated model (RuntimeError: A feasible solution was not found). Your constraints are too strict or conflicting. Please review the problem description and rewrite the constraints to avoid infeasibility."
                }
            # Otherwise, it's a general python script failure
            return {
                "success": False,
                "output": result.stderr,
                "feedback": f"Python script execution failed. Traceback:\n{result.stderr}"
            }
    except subprocess.TimeoutExpired:
        return {
             "success": False,
             "output": "Timeout",
             "feedback": "The script execution timed out after 30 seconds. Possibly the model is too complex or stuck in an infinite loop."
        }
    except Exception as e:
        return {
             "success": False,
             "output": str(e),
             "feedback": f"System error running script: {str(e)}"
        }
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
