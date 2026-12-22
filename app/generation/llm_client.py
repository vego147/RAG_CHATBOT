
from groq import Groq
from openai import OpenAI

from app.config import settings


def get_llm_client():
    provider = settings.LLM_PROVIDER.strip().lower()

    if provider == "groq":
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is missing.")

        if not settings.GROQ_MODEL:
            raise ValueError("GROQ_MODEL is missing.")

        client = Groq(api_key=settings.GROQ_API_KEY)
        return client, settings.GROQ_MODEL

    elif provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is missing.")

        if not settings.OPENAI_MODEL:
            raise ValueError("OPENAI_MODEL is missing.")

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        return client, settings.OPENAI_MODEL

    else:
        raise ValueError(
            f"Unsupported LLM provider: {provider}. "
            "Choose 'groq' or 'openai'."
        )
