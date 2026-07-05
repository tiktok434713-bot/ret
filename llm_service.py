import os
from openai import AsyncOpenAI

class LLMService:
    def __init__(self):
        self.base_url = os.getenv("LLM_BASE_URL", "http://vllm-service:8000/v1")
        self.api_key = os.getenv("LLM_API_KEY", "dummy-key")
        self.client = AsyncOpenAI(base_url=self.base_url, api_key=self.api_key)
        self.model = os.getenv("LLM_MODEL", "qwen/qwen2.5-7b-instruct")

    async def generate_response_stream(self, prompt: str, system_prompt: str = "You are Nova AI, a helpful voice assistant. Answer concisely and in Bengali."):
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                stream=True
            )
            async for chunk in response:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
        except Exception as e:
            print(f"LLM Error: {e}")
            yield f"দুঃখিত, কোনো সমস্যা হয়েছে: {e}"
