import os
import io
import warnings
import json
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import pdfplumber

from graph import build_graph

# Suppress harmless Pydantic warnings
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic.*")
warnings.filterwarnings("ignore", message=".*PydanticSerializationUnexpectedValue.*")

app = FastAPI(title="Autonomous OR Multi-Agent API")

# Mount the static directory to serve the frontend
os.makedirs("static", exist_ok=True)
app.mount("/dashboard", StaticFiles(directory="static", html=True), name="static")

pipeline = build_graph()

class SolveRequest(BaseModel):
    problem_description: str

@app.post("/api/extract-pdf")
async def extract_pdf(file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    text_content = ""
    try:
        contents = await file.read()
        with pdfplumber.open(io.BytesIO(contents)) as pdf:
            for page in pdf.pages:
                text_content += page.extract_text() + "\n"
                
        return {"text": text_content.strip()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}")

def serialize_event(event):
    """Safely serialize LangGraph events containing Pydantic models."""
    safe_event = {}
    for node_name, state_updates in event.items():
        safe_state = {}
        for k, v in state_updates.items():
            if k == "schema" and v is not None:
                safe_state[k] = v.model_dump()
            else:
                safe_state[k] = v
        safe_event[node_name] = safe_state
    return safe_event

@app.post("/api/solve")
async def solve_problem(request: SolveRequest):
    if not request.problem_description.strip():
        raise HTTPException(status_code=400, detail="Problem description cannot be empty.")
    
    initial_state = {
        "problem_description": request.problem_description,
        "iteration_count": 0
    }
    
    async def event_generator():
        try:
            for event in pipeline.stream(initial_state, stream_mode="updates"):
                yield json.dumps(serialize_event(event)) + "\n"
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield json.dumps({"error": {"detail": str(e)}}) + "\n"

    return StreamingResponse(event_generator(), media_type="application/x-ndjson")

@app.get("/")
def redirect_to_dashboard():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/dashboard")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
