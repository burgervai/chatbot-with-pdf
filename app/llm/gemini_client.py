import os
import json
from typing import Optional, Dict, Any
from groq import Groq, RateLimitError
from app.utils.logger import logger
from app.config import LLMConfig

FALLBACK_MODELS = [
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
    "gemma2-9b-it",
]

class GroqClient:
    def __init__(self, config: LLMConfig = None):
        self.config = config or LLMConfig()
        self.client = None
        self._active_model = FALLBACK_MODELS[0]

    def configure(self, api_key: str = None) -> bool:
        try:
            api_key = api_key or os.getenv("GROQ_API_KEY")
            if not api_key:
                logger.error("GROQ_API_KEY not set")
                return False
            self.client = Groq(api_key=api_key)
            logger.info(f"Configured Groq with model: {self._active_model}")
            return True
        except Exception as e:
            logger.error(f"Failed to configure Groq: {e}")
            return False

    def is_configured(self) -> bool:
        return self.client is not None

    def generate(self, prompt: str, system_instruction: str = None) -> Optional[str]:
        if not self.is_configured():
            if not self.configure():
                return None

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self._active_model,
            messages=messages,
            temperature=self.config.TEMPERATURE,
            max_tokens=self.config.MAX_TOKENS,
        )
        return response.choices[0].message.content

    def generate_with_retry(self, prompt: str, system_instruction: str = None, max_retries: int = 3) -> Optional[str]:
        for attempt in range(max_retries):
            try:
                return self.generate(prompt, system_instruction)
            except RateLimitError:
                # Try next model in fallback list
                current_idx = FALLBACK_MODELS.index(self._active_model) if self._active_model in FALLBACK_MODELS else 0
                if current_idx + 1 < len(FALLBACK_MODELS):
                    self._active_model = FALLBACK_MODELS[current_idx + 1]
                    logger.warning(f"Rate limited, switching to {self._active_model}")
                else:
                    logger.error("All models rate limited")
                    return None
            except Exception as e:
                logger.error(f"Groq generation failed: {e}")
                return None
        return None

    def generate_structured(self, prompt: str, system_instruction: str = None) -> Optional[Dict[str, Any]]:
        text = self.generate_with_retry(prompt, system_instruction)
        if not text:
            return None
        try:
            start, end = text.find('{'), text.rfind('}') + 1
            if start >= 0 and end > start:
                return json.loads(text[start:end])
            return {"text": text}
        except json.JSONDecodeError:
            return {"text": text}

    def count_tokens(self, text: str) -> int:
        return len(text) // 4

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "configured": self.is_configured(),
            "model_name": self._active_model,
            "temperature": self.config.TEMPERATURE,
            "max_tokens": self.config.MAX_TOKENS,
        }


gemini_client = GroqClient()
GeminiClient = GroqClient  # alias for backward compat# same variable name, zero changes needed elsewhere