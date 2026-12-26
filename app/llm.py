from openai import OpenAI

from .config import Settings


class LLM:
    """The only place that talks to a model provider."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.embed_model = settings.embed_model
        self._chat = OpenAI(base_url=settings.chat_base_url, api_key=settings.chat_api_key, timeout=120)
        self._embed = OpenAI(base_url=settings.embed_base_url, api_key=settings.embed_api_key, timeout=120)

    def chat(self, messages: list[dict]) -> tuple[str, int]:
        """Return the reply and the total tokens used."""
        options = {}
        if self.settings.chat_temperature is not None:
            options["temperature"] = self.settings.chat_temperature
        result = self._chat.chat.completions.create(
            model=self.settings.chat_model, messages=messages, **options)
        return result.choices[0].message.content or "", result.usage.total_tokens if result.usage else 0

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), 64):
            result = self._embed.embeddings.create(
                model=self.embed_model, input=texts[start:start + 64], encoding_format="float")
            vectors += [item.embedding for item in result.data]
        return vectors
