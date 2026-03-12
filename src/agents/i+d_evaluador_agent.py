from typing import Dict, Any, List
from datetime import datetime
from .base_agent import BaseAgent
from src.core.models import ProyectoID, Empresa
import json

class IDEvaluatorAgent(BaseAgent):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("IDEvaluatorAgent", config)
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluar proyectos I+D según criterios CONCYTEC"""
        self.logger.info("Iniciando evaluación de proyectos I+D")
        
        proyectos = input_data.get("proyectos", [])
        empresa = input_data.get("empresa")
        
        resultados = []
        for proyecto_data in proyectos:
            evaluacion = await self._evaluar_proyecto(proyecto_data, empresa)
            resultados.append(evaluacion)
        
        return {
            "proyectos_evaluados": len(resultados),
            "proyectos_elegibles": len([r for r in resultados if r["elegible"]]),
            "resultados": resultados,
            "fecha_evaluacion": datetime.now().isoformat()
        }
    
    async def _evaluar_proyecto(self, proyecto_data: Dict, empresa: Empresa) -> Dict:
        """Evaluar proyecto individual según criterios CONCYTEC"""
        
        # Crear objeto proyecto
        proyecto = ProyectoID(
            id=proyecto_data.get("id", f"PROJ-{datetime.now().timestamp()}"),
            empresa_ruc=empresa.ruc if empresa else "",
            titulo=proyecto_data.get("titulo", ""),
            descripcion=proyecto_data.get("descripcion", ""),
            objetivos=proyecto_data.get("objetivos", []),
            metodologia=proyecto_data.get("metodologia", ""),
            presupuesto_total=proyecto_data.get("presupuesto_total", 0),
            duracion_meses=proyecto_data.get("duracion_meses", 0)
        )
        
        # Evaluar criterios CONCYTEC usando LLM
        prompt = f"""
        Evalúa el siguiente proyecto de I+D según los criterios de CONCYTEC (Ley 30309):
        
        Título: {proyecto.titulo}
        Descripción: {proyecto.descripcion}
        Objetivos: {', '.join(proyecto.objetivos)}
        Metodología: {proyecto.metodologia}
        
        Empresa:
        - RUC: {empresa.ruc if empresa else 'N/A'}
        - Sector: {empresa.sector if empresa else 'N/A'}
        - Ventas: {empresa.ventas_anuales_uit if empresa else 'N/A'} UIT
        
        Evalúa cada criterio y responde SOLO con JSON:
        {{
            "es_novedoso": bool,
            "justificacion_novedoso": "string",
            "es_creativo": bool,
            "justificacion_creativo": "string",
            "es_incierto": bool,
            "justificacion_incierto": "string",
            "es_sistematico": bool,
            "justificacion_sistematico": "string",
            "es_transferible": bool,
            "justificacion_transferible": "string",
            "score_final": float (0-100),
            "recomendaciones": ["string"]
        }}
        
        Criterios CONCYTEC:
        1. NOVEDOSO: Crea nuevo conocimiento o adapta conocimiento existente a nuevos contextos
        2. CREATIVO: Genera nuevos conceptos o ideas, no cambios rutinarios
        3. INCIERTO: No hay certeza del resultado final, costo o duración
        4. SISTEMÁTICO: Planificado, presupuestado y documentado
        5. TRANSFERIBLE: Los resultados pueden ser reproducidos o transferidos
        """
        
        try:
            response = await self.call_llm(prompt)
            evaluacion = json.loads(response)
            
            # Actualizar proyecto
            for criterio in ["novedoso", "creativo", "incierto", "sistematico", "transferible"]:
                setattr(proyecto, f"es_{criterio}", evaluacion.get(f"es_{criterio}", False))
            
            # Determinar elegibilidad
            elegible = all([
                evaluacion.get("es_novedoso", False),
                evaluacion.get("es_creativo", False),
                evaluacion.get("es_incierto", False),
                evaluacion.get("es_sistematico", False),
                evaluacion.get("es_transferible", False)
            ])
            
            return {
                "proyecto_id": proyecto.id,
                "titulo": proyecto.titulo,
                "evaluacion_criterios": {
                    "novedoso": evaluacion.get("es_novedoso", False),
                    "creativo": evaluacion.get("es_creativo", False),
                    "incierto": evaluacion.get("es_incierto", False),
                    "sistematico": evaluacion.get("es_sistematico", False),
                    "transferible": evaluacion.get("es_transferible", False)
                },
                "justificaciones": {
                    k: v for k, v in evaluacion.items() 
                    if "justificacion" in k
                },
                "score_final": evaluacion.get("score_final", 0),
                "elegible": elegible,
                "recomendaciones": evaluacion.get("recomendaciones", [])
            }
            
        except Exception as e:
            self.logger.error(f"Error evaluando proyecto: {e}")
            return {
                "proyecto_id": proyecto.id,
                "error": str(e),
                "elegible": False
            }