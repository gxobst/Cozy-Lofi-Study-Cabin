import os
import time
from dotenv import load_dotenv
try:
    from mistralai import Mistral
except ImportError:
    from mistralai.client import Mistral

load_dotenv()

from src.framework import run_with_mcp

mistral_client = Mistral(api_key=os.environ.get("MISTRAL_API_KEY", ""))

def is_rate_limit(e: Exception) -> bool:
    err_str = str(e).lower()
    return "429" in err_str or "rate limit" in err_str or "rate_limit" in err_str or "too many requests" in err_str or e.__class__.__name__ in ("RateLimitError", "OpenAIError")

class AlchemistAgent:
    async def evaluate_pairing(self, concept: str, metaphor: str, learner_id: str = "default_learner") -> str:
        prompt = (
            "You are The Concept Alchemist. Evaluate the conceptual analogy quality from 1 to 10. "
            "Use Azure AI Search grounding through context providers and include brief reasoning. "
            f"Concept: {concept}. Metaphor: {metaphor}."
        )
        try:
            return await run_with_mcp(prompt, learner_id=learner_id)
        except Exception as e:
            if is_rate_limit(e):
                retries = 5
                backoff = 1.0
                for attempt in range(retries):
                    try:
                        response = mistral_client.chat.complete(
                            model="mistral-large-latest",
                            messages=[{"role": "user", "content": prompt}]
                        )
                        return response.choices[0].message.content
                    except Exception as mistral_err:
                        if attempt == retries - 1:
                            raise mistral_err
                        time.sleep(backoff)
                        backoff *= 2
            else:
                raise e


alchemist_agent = AlchemistAgent()
