import os

from dotenv import load_dotenv
from agno.agent import Agent
from agno.models.google import Gemini

load_dotenv()


def _build_agent() -> Agent:
    api_key = os.getenv("GEMINI_API_KEY")
    model_id = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")

    return Agent(
        model=Gemini(id=model_id, api_key=api_key),
        markdown=False,
    )


def run_prompt(prompt: str) -> str:
    response = _build_agent().run(prompt)

    if response is None or response.content is None:
        return ""

    return response.get_content_as_string().strip()
