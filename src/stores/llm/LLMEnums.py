from enum import Enum


class LLMEnums(Enum):
    """
    Enum class for LLM (Language Model) related constants.
    """

    # Define your enum members here
    # GPT3 = "gpt-3"
    # GPT4 = "gpt-4"
    # BERT = "bert"
    # ROBERTA = "roberta"
    OPENAI = "OpenAI"
    COHERE = "Cohere"


class OpenAIEnums(Enum):
    """
    Enum class for OpenAI specific constants.
    """

    # Define your enum members here
    GPT3 = "gpt-3"
    GPT4 = "gpt-4"

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"