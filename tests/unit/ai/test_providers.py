import os
from unittest.mock import patch, MagicMock

import pytest
from codecto.ai.providers import DeepSeekProvider, GLMProvider, LocalProvider


class TestDeepSeekProvider:
    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test_key"})
    @patch("codecto.ai.providers.deepseek.OpenAI")
    def test_generate(self, mock_openai):
        # Setup mock
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "DeepSeek Mock Response"
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        provider = DeepSeekProvider()
        response = provider.generate("Test prompt", "System prompt")

        assert response == "DeepSeek Mock Response"
        mock_client.chat.completions.create.assert_called_once()
        _, kwargs = mock_client.chat.completions.create.call_args
        assert kwargs["model"] == "deepseek-v4-pro"
        assert len(kwargs["messages"]) == 2
        assert kwargs["messages"][0]["role"] == "system"
        assert kwargs["messages"][0]["content"] == "System prompt"
        assert kwargs["messages"][1]["role"] == "user"
        assert kwargs["messages"][1]["content"] == "Test prompt"

    @patch.dict(os.environ, clear=True)
    def test_missing_api_key(self):
        with pytest.raises(ValueError, match="DEEPSEEK_API_KEY environment variable is required."):
            DeepSeekProvider()


class TestGLMProvider:
    @patch.dict(os.environ, {"GLM_API_KEY": "test_key"})
    @patch("codecto.ai.providers.glm.OpenAI")
    def test_generate(self, mock_openai):
        # Setup mock
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "GLM Mock Response"
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        provider = GLMProvider()
        response = provider.generate("Test prompt", "System prompt")

        assert response == "GLM Mock Response"
        mock_client.chat.completions.create.assert_called_once()
        _, kwargs = mock_client.chat.completions.create.call_args
        assert kwargs["model"] == "z-ai/glm-5.2-free"


class TestLocalProvider:
    @patch("codecto.ai.providers.local.urllib.request.urlopen")
    def test_generate_success(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = b'{"response": "Local Mock Response"}'
        
        # urlopen acts as a context manager
        mock_context = MagicMock()
        mock_context.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_context

        provider = LocalProvider()
        response = provider.generate("Test prompt")

        assert response == "Local Mock Response"
        mock_urlopen.assert_called_once()
        
    @patch("codecto.ai.providers.local.urllib.request.urlopen")
    def test_generate_error(self, mock_urlopen):
        import urllib.error
        mock_urlopen.side_effect = urllib.error.URLError("Connection refused")

        provider = LocalProvider()
        with pytest.raises(RuntimeError, match="Failed to communicate with Ollama"):
            provider.generate("Test prompt")
