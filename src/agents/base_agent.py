from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential
import openai
from dotenv import load_dotenv
import os

load_dotenv()

class BaseAgent(ABC):
    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config
        self.logger = logging.getLogger(f"agent.{name}")
        self.setup_logging()
        
        # Configurar OpenAI
        openai.api_key = os.getenv("OPENAI_API_KEY")
        self.model = config.get("model", "gpt-4")
        
    def setup_logging(self):
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
    
    @abstractmethod
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Procesar entrada y generar salida"""
        pass
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def call_llm(self, prompt: str, temperature: float = 0.3) -> str:
        """Llamar a LLM con reintentos"""
        try:
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Eres un agente experto en evaluación de empresas y proyectos I+D."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature
            )
            return response.choices[0].message.content
        except Exception as e:
            self.logger.error(f"Error calling LLM: {e}")
            raise
    
    def save_results(self, data: Dict[str, Any], filename: Optional[str] = None):
        """Guardar resultados"""
        if not filename:
            filename = f"{self.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        import json
        with open(f"data/output/{filename}", 'w') as f:
            json.dump(data, f, indent=2, default=str)
        self.logger.info(f"Results saved to {filename}")