import os
from openai import OpenAI

class GLMProvider:
    """
    AI Provider for GLM-5.2 models using Zenmux API (OpenAI compatible).
    """
    def __init__(self, api_key: str | None = None, base_url: str = "https://zenmux.ai/api/v1"):
        self.api_key = api_key or os.environ.get("GLM_API_KEY")
        self.base_url = base_url
        if not self.api_key:
            raise ValueError("GLM_API_KEY environment variable is required.")
            
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        self.model = "z-ai/glm-5.2-free"

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages)

    def chat(self, messages: list[dict[str, str]]) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=False
        )
        return response.choices[0].message.content or ""
