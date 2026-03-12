import aiohttp
import asyncio
from typing import Dict, Any, List, Optional
import os
from dotenv import load_dotenv

load_dotenv()

class SunatConnector:
    def __init__(self):
        self.api_key = os.getenv("SUNAT_API_KEY")
        self.base_url = "https://api.sunat.gob.pe/v1"
        
    async def get_empresas_activas(self, limite: int = 100) -> List[Dict]:
        """Obtener empresas activas de SUNAT"""
        # Simulación - en producción sería una llamada real a API
        await asyncio.sleep(0.1)
        
        # Datos de ejemplo
        return [
            {
                "ruc": "20123456789",
                "razon_social": "Agroindustria Los Andes SAC",
                "tipo": "micro",
                "ciiu": "0113",
                "fecha_constitucion": "2018-05-15",
                "ventas_anuales": 500000,
                "num_trabajadores": 5
            },
            {
                "ruc": "20456789123",
                "razon_social": "Tecnología Digital Perú EIRL",
                "tipo": "micro",
                "ciiu": "6201",
                "fecha_constitucion": "2019-08-22",
                "ventas_anuales": 350000,
                "num_trabajadores": 4
            },
            {
                "ruc": "20678912345",
                "razon_social": "Manufacturas Textiles del Sur SA",
                "tipo": "pequena",
                "ciiu": "1311",
                "fecha_constitucion": "2015-03-10",
                "ventas_anuales": 1200000,
                "num_trabajadores": 25
            }
        ][:limite]

class ProduceConnector:
    def __init__(self):
        self.api_key = os.getenv("PRODUCE_API_KEY")
        self.base_url = "https://api.produce.gob.pe/v1"
        
    async def get_mipymes(self) -> List[Dict]:
        """Obtener datos de MIPYMES de PRODUCE"""
        await asyncio.sleep(0.1)
        return [
            {
                "ruc": "20123456789",
                "sector": "agroindustria",
                "nivel_madurez": "basico",
                "programas_apoyo": ["Innóvate Perú"]
            },
            {
                "ruc": "20456789123",
                "sector": "tecnologia",
                "nivel_madurez": "intermedio",
                "programas_apoyo": ["Startup Perú"]
            }
        ]

class MtpeConnector:
    def __init__(self):
        self.api_key = os.getenv("MTPE_API_KEY")
        self.base_url = "https://api.mtpe.gob.pe/v1"
        
    async def get_planilla_electronica(self, ruc: str) -> Dict:
        """Obtener datos de planilla electrónica"""
        await asyncio.sleep(0.1)
        return {
            "ruc": ruc,
            "total_trabajadores": 5,
            "tipo_contrato": ["indefinido", "plazo_fijo"],
            "sueldo_promedio": 1800
        }
    