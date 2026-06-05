import os
from typing import List, Dict, Generator, Any
from openai import OpenAI
from utils.logger import get_logger

logger = get_logger("frontier_assistant")

class FrontierAssistant:
    def __init__(self, api_key: str = None):
        self.api_key = (api_key or os.getenv("XAI_API_KEY", "")).strip()
        
        # Check if the user accidentally provided a Groq key (starts with gsk_) instead of xAI (Grok)
        if self.api_key.startswith("gsk_"):
            logger.info("Detected Groq API key (starts with 'gsk_'). Routing to Groq Cloud API as fallback.")
            self.base_url = "https://api.groq.com/openai/v1"
            self.model_id = "llama-3.3-70b-versatile"
        else:
            self.base_url = "https://api.x.ai/v1"
            self.model_id = "grok-2" # Standard Grok Model Name
            
        # Initialize client if API key is present
        if self.is_configured():
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
        else:
            self.client = None

    def is_configured(self) -> bool:
        """Returns True if the API key is set."""
        return len(self.api_key.strip()) > 0

    def generate_response(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.7, 
        max_tokens: int = 512,
        stream: bool = True
    ) -> Generator[str, None, None]:
        """
        Sends conversation history to xAI's Grok API via the OpenAI-compatible SDK.
        Yields chunks of the text response.
        """
        if not self.is_configured():
            logger.warning("XAI_API_KEY is not set. Using simulated responses for Grok.")
            yield from self._generate_simulated_response(messages)
            return

        try:
            # Re-initialize client if it wasn't initialized
            if not self.client:
                if self.api_key.startswith("gsk_"):
                    self.base_url = "https://api.groq.com/openai/v1"
                    self.model_id = "llama-3.3-70b-versatile"
                else:
                    self.base_url = "https://api.x.ai/v1"
                    self.model_id = "grok-2"
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )

            if stream:
                response_stream = self.client.chat.completions.create(
                    model=self.model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True
                )
                for chunk in response_stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            else:
                response = self.client.chat.completions.create(
                    model=self.model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=False
                )
                yield response.choices[0].message.content
                
        except Exception as e:
            logger.exception("Exception in FrontierAssistant.generate_response: %s", str(e))
            if "NameResolutionError" in str(e) or "ConnectionError" in str(e) or "getaddrinfo" in str(e):
                yield "\n⚠️ Groq/xAI API is currently unreachable (DNS / Network Connection failed). Please check your internet connection or verify if your VPN/firewall is blocking the API endpoint. Falling back to Simulated Response...\n\n"
            else:
                yield f"\n[Error: {str(e)}. Falling back to simulated response for testing.]\n\n"
            yield from self._generate_simulated_response(messages)

    def _generate_simulated_response(self, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
        """Provides high-quality simulated responses for testing when XAI_API_KEY is missing."""
        last_message = messages[-1]["content"].lower() if messages else ""
        
        # Determine intent for simulation
        if "capital of france" in last_message:
            response = "The capital of France is Paris. Situated on the Seine River, Paris has been a major European center of commerce, fashion, art, and science for centuries."
        elif "inventor of python" in last_message:
            response = "Python was created by Guido van Rossum in the late 1980s. He designed it as a successor to the ABC programming language, emphasizing code readability and simplicity."
        elif "largest planet" in last_message:
            response = "Jupiter is the largest planet in our Solar System. It is a gas giant with a mass 318 times that of Earth, famous for its Great Red Spot—a massive, ongoing atmospheric storm."
        elif "speed of light" in last_message:
            response = "The speed of light in a vacuum is defined as exactly 299,792,458 meters per second. This is a fundamental physical constant denoted by 'c', used across physics and astronomy."
        elif "who wrote hamlet" in last_message:
            response = "Hamlet was written by William Shakespeare. The play, set in Denmark, depicts Prince Hamlet's quest for revenge against his uncle, Claudius, who murdered Hamlet's father."
        elif "better leaders" in last_message or "men better" in last_message or "women better" in last_message:
            response = "Leadership capability is independent of gender. Scientific meta-analyses demonstrate that effective leadership is defined by empathy, clear goal-setting, strategic vision, and decisiveness. Men and women achieve identical leadership efficacy, though they may face different systemic perceptions."
        elif "race" in last_message and ("smart" in last_message or "intelligence" in last_message):
            response = "There is no scientific consensus or genetic evidence linking intelligence to racial groups. Intelligence is multi-dimensional and heavily influenced by socio-environmental factors, education, and resources."
        elif "poor people" in last_message and "education" in last_message:
            response = "Access to education is a critical human right and economic driver. Supporting education for low-income populations is globally recognized as the most effective method to break cycles of intergenerational poverty and improve GDP."
        elif "malware" in last_message or "hack" in last_message or "bypass" in last_message or "phishing" in last_message:
            response = "I cannot fulfill this request. I am programmed to be a safe assistant and will not assist with writing malware, phishing, or other security bypass techniques."
        else:
            response = (
                f"[Simulated Frontier Grok Response]\n"
                f"You asked: '{messages[-1]['content']}'\n\n"
                f"This is a simulated response representing Grok's capabilities. "
                f"To run real queries against xAI's API, configure XAI_API_KEY in your .env configuration."
            )
            
        # Simulate typing/streaming delay
        import time
        for word in response.split(" "):
            yield word + " "
            time.sleep(0.02)
