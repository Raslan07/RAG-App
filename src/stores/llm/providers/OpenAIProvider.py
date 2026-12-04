from ..LLMinterface import LLMInterface
from openai import OpenAI
from typing import Optional
from ..LLMEnums import OpenAIEnums
import logging

class OpenAIProvider(LLMInterface):
    def __init__(
        self,
        api_key: str,
        api_url: Optional[str] = None,
        default_input_max_characters: int = 2000,
        default_output_max_tokens: int = 2000,
        default_temperature: float = 0.1,
    ):
        self.api_key = api_key
        self.api_url = api_url
        self.default_input_max_characters = default_input_max_characters
        self.default_output_max_tokens = default_output_max_tokens
        self.default_temperature = default_temperature

        self.generation_model_id = None
        self.embedding_model_id = None
        self.embedding_model_size = None
        self.client = OpenAI(api_key=self.api_key, base_url=self.api_url)

        self.logger = logging.getLogger(__name__)

        def set_generation_model(self, model_name: str):
            self.generation_model_id = model_name
            self.logger.info(f"Generation model set to: {model_name}")

        def set_embedding_model(self, model_name: str, embedding_model_size: int):
            self.embedding_model_id = model_name
            self.embedding_model_size = embedding_model_size
            self.logger.info(f"Embedding model set to: {model_name}")

        def process_text(self,  text:str):
            return text[:self.default_input_max_characters.strip()]

        """
        Don't Forget to change the old implementation of chat.completions.create to Response API from OpenAI Doc client.responses.create() 
        more helpful , accurate and better respose from OpenAI API.
        best performance and more accurate response from OpenAI API.
        """
        def generate_text(
            self,
            prompt: str,
            max_output_token: Optional[int] = None,
            temperature: Optional[float] = None,
            chat_history: Optional[list] = None
        ):

            if not self.client:
                self.logger.error("OpenAI client is not initialized.")
                return None

            if not self.generation_model_id:
                self.logger.error("Generation model is not set")
                return None

            max_output_token = max_output_token if max_output_token else self.default_output_max_tokens
            temperature = temperature if temperature else self.default_temperature

            if chat_history is None:
                chat_history = []
                chat_history.append(self.construct_prompt(prompt = prompt, role = OpenAIEnums.USER.value))

            response = self.client.chat.completions.create(
                    model=self.generation_model_id,
                    messages=chat_history,
                    max_tokens=max_output_token,
                    temperature=temperature,
        )
            if not response or not response.choices or len(response.choices) == 0 or not response.choices[0].message:
                self.logger.error("No valid response received from OpenAI API.")
                return None

            return response.choices[0].message.content

        def embed_text(self, text: str, document_type: str):
            if not self.client:
                self.logger.error("OpenAI client is not initialized.")

            if not self.emdedding_model_id:
                self.logger.error(
                    "Embedding model is not set. Please set it using set_embedding_model()."
                )

            response = self.client.embeddings.create(
                model=self.embedding_model_id, input=text
            )

            if not response or not response.data or len(response.data) == 0:
                self.logger.error("No embedding data returned from OpenAI API.")
                return None

            return response.data[0].embedding

        def construct_prompt(self, prompt: str, role: str):
            return {
                "role":role,
                "content":self.process_text(prompt)
            }
