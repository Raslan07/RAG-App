from .LLMEnums import LLMEnums
from .providers import OpenAIProvider, CoHereProvider


class LLMProviderFactory:
    def __init__(self, config: dict):
        self.config = config

    def create(self, provider: str):
        provider = provider.upper()
        if provider == LLMEnums.OPENAI.value:
            if not self.config["OPENAI_API_KEY"]:
                raise ValueError("OPENAI_API_KEY is required for the OPENAI backend")
            return OpenAIProvider(  # pyright: ignore[reportAbstractUsage]
                self.config["OPENAI_API_KEY"],
                self.config["OPENAI_API_URL"],
                self.config["INPUT_DAFAULT_MAX_CHARACTERS"],
                self.config["GENERATION_DAFAULT_MAX_TOKENS"],
                self.config["GENERATION_DAFAULT_TEMPERATURE"],
            )

        if provider == LLMEnums.COHERE.value:
            if not self.config["COHERE_API_KEY"]:
                raise ValueError("COHERE_API_KEY is required for the COHERE backend")
            return CoHereProvider(
                self.config["COHERE_API_KEY"],
                self.config["INPUT_DAFAULT_MAX_CHARACTERS"],
                self.config["GENERATION_DAFAULT_MAX_TOKENS"],
                self.config["GENERATION_DAFAULT_TEMPERATURE"],
            )

        return None
