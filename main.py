import argparse
import warnings
from graph import build_graph

# Suppress harmless Pydantic warnings from LangChain
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")

def main():
    parser = argparse.ArgumentParser(description="Autonomous OR Multi-Agent Pipeline")
    parser.add_argument("--problem", type=str, required=True, help="Natural language description of the problem")
    args = parser.parse_args()

    app = build_graph()
    
    initial_state = {
        "problem_description": args.problem,
        "iteration_count": 0
    }
    
    print("\nStarting pipeline execution...\n")
    final_state = app.invoke(initial_state)
    
    print("\n" + "="*40 + "\n")
    print("======== FINAL PIPELINE RESULT ========")
    print(f"Success: {final_state['verification_success']}")
    print(f"Total Iterations: {final_state['iteration_count']}")
    
    if final_state["verification_success"]:
        print("Generated Pyomo Code:")
        print("-" * 40)
        print(final_state["pyomo_code"])
        print("-" * 40)
        print("Execution Output:")
        print(final_state["final_output"])
    else:
        print("Failed to generate valid code within iteration limit.")
        print("Last Feedback:")
        print(final_state["feedback"])
        print("Last Output:")
        print(final_state["final_output"])
        
    # Save the code to an output file as well
    if final_state["pyomo_code"]:
        with open("output_model.py", "w") as f:
            f.write(final_state["pyomo_code"])
        print("\nSaved generated model to 'output_model.py'")

if __name__ == "__main__":
    main()
