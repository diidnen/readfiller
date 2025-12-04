import os
from openai import OpenAI

class BaseLLM:
    def complete(self, prompt: str) -> str:
        raise NotImplementedError


class OpenAIModel(BaseLLM):
    def __init__(self, model_name: str):
        self.model_name = model_name

        api_key = os.environ.get("OPENAI_API_KEY")
        if api_key is None:
            raise RuntimeError("Missing environment variable: OPENAI_API_KEY")

        self.client = OpenAI(api_key=api_key)

    def complete(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        return response.choices[0].message.content


def get_model(name: str) -> BaseLLM:
    MODEL_MAP = {
        "gpt4.1nano": "gpt-4.1-nano",
        "gpt5nano": "gpt-5.0-nano",
    }

    if name not in MODEL_MAP:
        raise ValueError(f"Unknown model name: {name}. Supported: {list(MODEL_MAP.keys())}")

    actual = MODEL_MAP[name]
    return OpenAIModel(actual)
