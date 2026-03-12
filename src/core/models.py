from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum

class EmpresaTipo(str, Enum):
    MICRO = "micro"
    PEQUENA = "pequena"
    MEDIANA = "mediana"
    GRANDE = "grande"

class SectorEstrategico(str, Enum):
    AGRO = "agroindustria"
    MANUFACTURA = "manufactura"
    FINTECH = "fintech"
    LOGISTICA = "logistica"
    TECNOLOGIA = "tecnologia"

class Empresa(BaseModel):
    ruc: str
    razon_social: str
    nombre_comercial: Optional[str]
    tipo: EmpresaTipo
    sector: SectorEstrategico
    antiguedad: int  # años
    ventas_anuales_uit: float
    num_trabajadores: int
    fecha_constitucion: datetime
    estado: str = "activo"
    
    @validator('ventas_anuales_uit')
    def validar_ventas_micro(cls, v, values):
        if values.get('tipo') == EmpresaTipo.MICRO and v >= 150:
            raise ValueError('Microempresa no puede tener ventas >= 150 UIT')
        return v

class MadurezDigital(BaseModel):
    presencia_redes_sociales: bool = False
    ecommerce_basico: bool = False
    facturacion_electronica: bool = False
    erp_implementado: bool = False
    automatizacion_procesos: bool = False
    ia_implementada: bool = False
    score_general: float = 0.0  # 0-100
    
    def calcular_score(self):
        pesos = {
            'presencia_redes_sociales': 10,
            'ecommerce_basico': 15,
            'facturacion_electronica': 20,
            'erp_implementado': 20,
            'automatizacion_procesos': 20,
            'ia_implementada': 15
        }
        
        score = 0
        for attr, peso in pesos.items():
            if getattr(self, attr):
                score += peso
        self.score_general = score
        return score

class ProyectoID(BaseModel):
    id: str
    empresa_ruc: str
    titulo: str
    descripcion: str
    objetivos: List[str]
    metodologia: str
    presupuesto_total: float
    duracion_meses: int
    fecha_inicio: Optional[datetime]
    fecha_fin: Optional[datetime]
    
    # Criterios CONCYTEC
    es_novedoso: bool = False
    es_creativo: bool = False
    es_incierto: bool = False
    es_sistematico: bool = False
    es_transferible: bool = False
    
    def evaluar_criterios_concytec(self) -> Dict[str, bool]:
        return {
            "novedoso": self.es_novedoso,
            "creativo": self.es_creativo,
            "incierto": self.es_incierto,
            "sistematico": self.es_sistematico,
            "transferible": self.es_transferible
        }
    
    def es_elegible(self) -> bool:
        criterios = self.evaluar_criterios_concytec()
        return all(criterios.values())

class EvaluacionEmpresa(BaseModel):
    empresa: Empresa
    madurez_digital: MadurezDigital
    score_potencial: float = 0.0
    ranking: int = 0
    fecha_evaluacion: datetime = Field(default_factory=datetime.now)
    recomendacion: Optional[str]
    proyectos_sugeridos: List[ProyectoID] = []