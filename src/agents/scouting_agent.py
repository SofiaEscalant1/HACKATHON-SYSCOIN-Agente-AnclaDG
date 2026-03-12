from typing import Dict, Any, List
import pandas as pd
from datetime import datetime
from .base_agent import BaseAgent
from src.core.models import Empresa, MadurezDigital, EvaluacionEmpresa, SectorEstrategico
from src.utils.api_connectors import SunatConnector, ProduceConnector
import asyncio

class ScoutingAgent(BaseAgent):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("ScoutingAgent", config)
        self.sunat = SunatConnector()
        self.produce = ProduceConnector()
        self.uit_value = config.get("uit_value", 5150)  # UIT 2024 aprox
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Procesar búsqueda de empresas elegibles"""
        self.logger.info("Iniciando proceso de scouting")
        
        # Obtener empresas de fuentes
        empresas = await self._fetch_empresas()
        
        # Filtrar por criterios legales
        empresas_filtradas = self._filtrar_por_ley_30056(empresas)
        
        # Evaluar madurez digital
        empresas_con_madurez = await self._evaluar_madurez_digital(empresas_filtradas)
        
        # Calcular score y ranking
        empresas_evaluadas = self._calcular_score_y_ranking(empresas_con_madurez)
        
        # Generar reporte
        reporte = self._generar_reporte(empresas_evaluadas)
        
        return {
            "total_empresas_analizadas": len(empresas),
            "empresas_elegibles": len(empresas_filtradas),
            "empresas_gacela": len([e for e in empresas_evaluadas if e.score_potencial > 70]),
            "ranking": [e.dict() for e in empresas_evaluadas[:10]],
            "reporte_completo": reporte,
            "fecha_proceso": datetime.now().isoformat()
        }
    
    async def _fetch_empresas(self) -> List[Dict]:
        """Obtener empresas de múltiples fuentes"""
        empresas = []
        
        # Simular consulta a SUNAT
        sunat_data = await self.sunat.get_empresas_activas(
            limite=self.config.get("limite_empresas", 1000)
        )
        empresas.extend(sunat_data)
        
        # Consultar PRODUCE
        produce_data = await self.produce.get_mipymes()
        empresas.extend(produce_data)
        
        return empresas
    
    def _filtrar_por_ley_30056(self, empresas: List[Dict]) -> List[Empresa]:
        """Filtrar empresas que cumplen Ley 30056"""
        filtradas = []
        
        for emp in empresas:
            try:
                empresa = Empresa(
                    ruc=emp['ruc'],
                    razon_social=emp['razon_social'],
                    tipo=emp.get('tipo', 'micro'),
                    sector=self._determinar_sector(emp.get('ciiu', '')),
                    antiguedad=self._calcular_antiguedad(emp.get('fecha_constitucion')),
                    ventas_anuales_uit=emp.get('ventas_anuales', 0) / self.uit_value,
                    num_trabajadores=emp.get('num_trabajadores', 0),
                    fecha_constitucion=datetime.strptime(
                        emp.get('fecha_constitucion', '2020-01-01'), 
                        '%Y-%m-%d'
                    )
                )
                
                # Criterios de filtrado
                if (empresa.tipo == "micro" and 
                    empresa.ventas_anuales_uit < 150 and 
                    empresa.antiguedad >= 2):
                    filtradas.append(empresa)
                    
            except Exception as e:
                self.logger.error(f"Error filtrando empresa {emp.get('ruc')}: {e}")
                
        return filtradas
    
    def _determinar_sector(self, ciiu: str) -> SectorEstrategico:
        """Determinar sector basado en código CIIU"""
        # Mapeo simplificado de CIIU a sectores
        mapping = {
            '01': SectorEstrategico.AGRO,
            '10': SectorEstrategico.MANUFACTURA,
            '11': SectorEstrategico.MANUFACTURA,
            '62': SectorEstrategico.TECNOLOGIA,
            '63': SectorEstrategico.TECNOLOGIA,
        }
        
        prefix = ciiu[:2] if len(ciiu) >= 2 else '00'
        return mapping.get(prefix, SectorEstrategico.MANUFACTURA)
    
    def _calcular_antiguedad(self, fecha_str: str) -> int:
        """Calcular antigüedad en años"""
        fecha = datetime.strptime(fecha_str, '%Y-%m-%d')
        return (datetime.now() - fecha).days // 365
    
    async def _evaluar_madurez_digital(self, empresas: List[Empresa]) -> List[Dict]:
        """Evaluar madurez digital de cada empresa"""
        resultados = []
        
        for empresa in empresas:
            madurez = MadurezDigital()
            
            # Simular análisis de presencia digital
            prompt = f"""
            Analiza la madurez digital de la siguiente empresa:
            RUC: {empresa.ruc}
            Razón Social: {empresa.razon_social}
            Sector: {empresa.sector}
            
            Evalúa cada aspecto y responde solo con JSON:
            {{
                "presencia_redes_sociales": bool,
                "ecommerce_basico": bool,
                "facturacion_electronica": bool,
                "erp_implementado": bool,
                "automatizacion_procesos": bool,
                "ia_implementada": bool
            }}
            """
            
            try:
                response = await self.call_llm(prompt)
                import json
                data = json.loads(response)
                
                for key, value in data.items():
                    setattr(madurez, key, value)
                
                madurez.calcular_score()
                
                resultados.append({
                    "empresa": empresa,
                    "madurez_digital": madurez
                })
                
            except Exception as e:
                self.logger.error(f"Error evaluando madurez de {empresa.ruc}: {e}")
                
            await asyncio.sleep(0.5)  # Rate limiting
            
        return resultados
    
    def _calcular_score_y_ranking(self, empresas_con_madurez: List[Dict]) -> List[EvaluacionEmpresa]:
        """Calcular score y ranking de empresas"""
        evaluaciones = []
        
        for item in empresas_con_madurez:
            empresa = item["empresa"]
            madurez = item["madurez_digital"]
            
            # Calcular score potencial
            score_potencial = (
                madurez.score_general * 0.3 +
                (empresa.ventas_anuales_uit / 150) * 100 * 0.4 +
                (empresa.antiguedad / 10) * 100 * 0.3
            )
            
            evaluacion = EvaluacionEmpresa(
                empresa=empresa,
                madurez_digital=madurez,
                score_potencial=min(score_potencial, 100)
            )
            
            evaluaciones.append(evaluacion)
        
        # Ordenar por score y asignar ranking
        evaluaciones.sort(key=lambda x: x.score_potencial, reverse=True)
        for i, ev in enumerate(evaluaciones, 1):
            ev.ranking = i
            ev.recomendacion = self._generar_recomendacion(ev)
        
        return evaluaciones
    
    def _generar_recomendacion(self, evaluacion: EvaluacionEmpresa) -> str:
        """Generar recomendación personalizada"""
        if evaluacion.score_potencial >= 80:
            return "ALTO POTENCIAL: Ideal para inversión inmediata en digitalización"
        elif evaluacion.score_potencial >= 60:
            return "POTENCIAL MEDIO: Requiere fortalecimiento en áreas específicas"
        else:
            return "BAJO POTENCIAL: Necesita maduración operativa antes de invertir"
    
    def _generar_reporte(self, evaluaciones: List[EvaluacionEmpresa]) -> Dict:
        """Generar reporte consolidado"""
        return {
            "total_evaluadas": len(evaluaciones),
            "distribucion_scores": {
                "alto": len([e for e in evaluaciones if e.score_potencial >= 80]),
                "medio": len([e for e in evaluaciones if 60 <= e.score_potencial < 80]),
                "bajo": len([e for e in evaluaciones if e.score_potencial < 60])
            },
            "top_10_gacelas": [
                {
                    "ruc": e.empresa.ruc,
                    "razon_social": e.empresa.razon_social,
                    "score": e.score_potencial,
                    "madurez_digital": e.madurez_digital.score_general,
                    "recomendacion": e.recomendacion
                }
                for e in evaluaciones[:10]
            ],
            "sectores_analizados": list(set(e.empresa.sector for e in evaluaciones))
        }
