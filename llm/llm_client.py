"""LLM client wrapper used by the analysis and reflection nodes."""

from openai import OpenAI

from config.settings import settings


class LLMClient:
    """Wrapper class for communicating with the configured LLM provider."""

    def __init__(self, model: str = None):
        self.provider = settings.LLM_PROVIDER
        self.model = model or settings.LLM_MODEL
        self.client = None

        if self.provider == "openai":
            api_key = settings.OPENAI_API_KEY
            if not api_key:
                raise ValueError("OPENAI_API_KEY is missing or empty in configuration.")
            self.client = OpenAI(api_key=api_key)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def generate(self, prompt: str) -> str:
        """Generates a response from the LLM model."""

        if not self.client:
            return "[LLM Error] Client is not initialized."

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"[LLM Error] {e}"


def call_llm(prompt: str) -> str:
    """Convenience function to call the configured LLM."""

    client = LLMClient()
    return client.generate(prompt)
