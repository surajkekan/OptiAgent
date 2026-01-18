import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

def get_llm(temperature=0.0):
    """
    Returns an LLM instance connected to a local LM Studio API.
    LM Studio generally hosts its API at http://localhost:1234/v1
    We use Qwen 2.5 Coder model as requested.
    """
    base_url = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
    return ChatOpenAI(
        base_url=base_url,
        api_key="lm-studio", # LM Studio doesn't require an actual API key
        model="qwen-2.5-coder", # The exact model name typically doesn't matter much for LM Studio, as it uses the loaded model. But Qwen 2.5 Coder is specified.
        temperature=temperature,
        max_tokens=2048,
    )
