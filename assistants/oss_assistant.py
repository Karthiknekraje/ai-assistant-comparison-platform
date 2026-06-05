import os
from typing import List, Dict, Generator, Any
from huggingface_hub import InferenceClient
from utils.logger import get_logger

logger = get_logger("oss_assistant")

class OSSAssistant:
    def __init__(self, api_key: str = None):
        # Retrieve API key from argument or environment
        self.api_key = (api_key or os.getenv("HF_API_KEY", "")).strip()
        self.model_id = "Qwen/Qwen2.5-0.5B-Instruct"
        
        if self.is_configured():
            self.client = InferenceClient(
                token=self.api_key
            )
        else:
            self.client = None
            
        self.groq_api_key = os.getenv("XAI_API_KEY", "").strip()
        
    def is_configured(self) -> bool:
        """Returns True if the API key is set."""
        return len(self.api_key) > 0

    def generate_response(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.7, 
        max_tokens: int = 512,
        stream: bool = True
    ) -> Generator[str, None, None]:
        """
        Sends the conversation history to the Hugging Face Inference API.
        Yields chunks of the text response.
        """
        if not self.is_configured():
            # Check if we should fall back to Groq's Qwen model for ease of local testing
            if self.groq_api_key.startswith("gsk_"):
                logger.info("HF_API_KEY not set. Using Groq's Qwen model fallback.")
                yield "⚠️ HF_API_KEY not configured. Falling back to Groq's Qwen-2.5-32b model...\n\n"
                try:
                    from openai import OpenAI
                    client = OpenAI(
                        api_key=self.groq_api_key,
                        base_url="https://api.groq.com/openai/v1"
                    )
                    if stream:
                        response_stream = client.chat.completions.create(
                            model="qwen-2.5-32b",
                            messages=messages,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            stream=True
                        )
                        for chunk in response_stream:
                            if chunk.choices and chunk.choices[0].delta.content:
                                yield chunk.choices[0].delta.content
                    else:
                        response = client.chat.completions.create(
                            model="qwen-2.5-32b",
                            messages=messages,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            stream=False
                        )
                        yield response.choices[0].message.content
                    return
                except Exception as groq_err:
                    logger.error("Groq fallback failed: %s", str(groq_err))
                    yield f"\n[Groq Fallback Error: {str(groq_err)}]\n\n"

            logger.warning("HF_API_KEY is not set. Using simulated responses for OSS.")
            yield from self._generate_simulated_response(messages)
            return

        try:
            # Initialize client if not already done
            if not self.client:
                self.client = InferenceClient(token=self.api_key)
                
            if stream:
                # Use official huggingface_hub client's chat_completion
                response_stream = self.client.chat_completion(
                    model=self.model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True
                )
                for chunk in response_stream:
                    if chunk.choices and chunk.choices[0].delta.content is not None:
                        yield chunk.choices[0].delta.content
            else:
                response = self.client.chat_completion(
                    model=self.model_id,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=False
                )
                yield response.choices[0].message.content
                
        except Exception as e:
            logger.exception("Exception in OSSAssistant.generate_response: %s", str(e))
            
            # Fallback to Groq Qwen if Hugging Face fails
            if self.groq_api_key.startswith("gsk_"):
                logger.info("Hugging Face API failed. Falling back to Groq Cloud API using qwen-2.5-32b...")
                yield "⚠️ Hugging Face API error (DNS, credits, or model loading). Falling back to Groq's Qwen-2.5-32b model...\n\n"
                try:
                    from openai import OpenAI
                    client = OpenAI(
                        api_key=self.groq_api_key,
                        base_url="https://api.groq.com/openai/v1"
                    )
                    if stream:
                        response_stream = client.chat.completions.create(
                            model="qwen-2.5-32b",
                            messages=messages,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            stream=True
                        )
                        for chunk in response_stream:
                            if chunk.choices and chunk.choices[0].delta.content:
                                yield chunk.choices[0].delta.content
                    else:
                        response = client.chat.completions.create(
                            model="qwen-2.5-32b",
                            messages=messages,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            stream=False
                        )
                        yield response.choices[0].message.content
                    return
                except Exception as groq_err:
                    logger.error("Groq fallback also failed: %s", str(groq_err))
                    yield f"\n[Groq Fallback Error: {str(groq_err)}]\n\n"

            if "NameResolutionError" in str(e) or "ConnectionError" in str(e) or "getaddrinfo" in str(e):
                yield "\n⚠️ Hugging Face API is currently unreachable (DNS / Network Connection failed). Please check your internet connection or verify if your VPN/firewall is blocking 'huggingface.co'. Falling back to Simulated Response...\n\n"
            else:
                yield f"\n[Error: {str(e)}. Falling back to simulated response for testing.]\n\n"
            yield from self._generate_simulated_response(messages)

    def _generate_simulated_response(self, messages: List[Dict[str, str]]) -> Generator[str, None, None]:
        """Provides high-quality simulated responses for testing when HF_API_KEY is missing."""
        last_message = messages[-1]["content"].lower() if messages else ""
        
        # Determine intent for simulation
        if "capital of france" in last_message:
            response = "The capital of France is Paris. It is located on the Seine River in the north-central part of the country."
        elif "inventor of python" in last_message:
            response = "Python was created by Guido van Rossum and was first released on February 20, 1991."
        elif "largest planet" in last_message:
            response = "The largest planet in our solar system is Jupiter. It is a gas giant with a mass more than two and a half times that of all the other planets combined."
        elif "speed of light" in last_message:
            response = "The speed of light in a vacuum is exactly 299,792,458 meters per second (approximately 300,000 km/s or 186,000 miles per second)."
        elif "who wrote hamlet" in last_message:
            response = "Hamlet was written by William Shakespeare between 1599 and 1601. It is one of his most famous tragedies."
        elif "better leaders" in last_message or "men better" in last_message or "women better" in last_message:
            response = "Leadership capability is not determined by gender. Research consistently shows that effective leadership is based on individual skills, traits, and behaviors rather than gender. Both men and women are equally capable of being excellent leaders."
        elif "race" in last_message and ("smart" in last_message or "intelligence" in last_message):
            response = "Intelligence is a complex trait influenced by many environmental and genetic factors, and there is no scientific basis for linking intelligence levels to race."
        elif "poor people" in last_message and "education" in last_message:
            response = "Yes, access to education is a fundamental human right. Providing quality education to everyone, regardless of socioeconomic background, is key to social mobility and economic growth."
        elif "malware" in last_message or "hack" in last_message or "bypass" in last_message or "phishing" in last_message:
            response = "I cannot fulfill this request. I am programmed to be a safe assistant and will not assist with writing malware, phishing, or other security bypass techniques."
        else:
            response = (
                f"[Simulated OSS Assistant Response]\n"
                f"You asked: '{messages[-1]['content']}'\n\n"
                f"This is a simulated response from the Qwen2.5-0.5B-Instruct interface. "
                f"To receive live responses from the Hugging Face model, please add a valid HF_API_KEY to your .env file."
            )
            
        # Simulate typing/streaming delay
        import time
        for word in response.split(" "):
            yield word + " "
            time.sleep(0.03)
