import json
import urllib.request
import urllib.error
from typing import Optional

from codecto.ai.providers.base import BaseProvider


class LocalProvider(BaseProvider):
    """
    Ollama integration for local LLM inference.
    """

    def __init__(self, model: str = "deepseek-r1", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url.rstrip("/")

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False
        }
        
        if system_prompt:
            payload["system"] = system_prompt

        return self._make_request(url, payload).get("response", "")

    def chat(self, messages: list[dict[str, str]]) -> str:
        url = f"{self.base_url}/api/chat"
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }

        return self._make_request(url, payload).get("message", {}).get("content", "")

    def _make_request(self, url: str, payload: dict) -> dict:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url, 
            data=data, 
            headers={"Content-Type": "application/json"}
        )
        
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise RuntimeError(f"Failed to communicate with Ollama at {self.base_url}: {e}")
