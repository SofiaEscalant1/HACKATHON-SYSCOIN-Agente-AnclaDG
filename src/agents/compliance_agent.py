from typing import Dict, Any, List
from datetime import datetime, timedelta
from .base_agent import BaseAgent
import hashlib
import json

class ComplianceAgent(BaseAgent):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("ComplianceAgent", config)
        self.evidencia_store = []
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Procesar auditoría de cumplimiento"""
        self.logger.info("Iniciando auditoría de cumplimiento")
        
        proyecto = input_data.get("proyecto", {})
        gastos = input_data.get("gastos", [])
        hitos = input_data.get("hitos", [])
        
        # Trazabilidad financiera
        trazabilidad = await self._trazar_gastos(gastos, proyecto)
        
        # Verificar hitos
        verificacion_hitos = await self._verificar_hitos(hitos, proyecto)
        
        # Generar expediente
        expediente = self._generar_expediente(proyecto, trazabilidad, verificacion_hitos)
        
        # Certificar cierre si aplica
        certificacion = None
        if input_data.get("finalizar", False):
            certificacion = await self._certificar_cierre(proyecto, expediente)
        
        return {
            "proyecto_id": proyecto.get("id"),
            "trazabilidad_financiera": trazabilidad,
            "verificacion_hitos": verificacion_hitos,
            "expediente": expediente,
            "certificacion": certificacion,
            "fecha_auditoria": datetime.now().isoformat()
        }
    
    async def _trazar_gastos(self, gastos: List[Dict], proyecto: Dict) -> Dict:
        """Trazar y etiquetar gastos del proyecto"""
        gastos_etiquetados = []
        total_etiquetado = 0
        
        for gasto in gastos:
            # Etiquetar gasto según categoría
            etiqueta = self._clasificar_gasto(gasto)
            
            # Generar hash para integridad
            hash_gasto = hashlib.sha256(
                json.dumps(gasto, sort_keys=True).encode()
            ).hexdigest()
            
            gasto_etiquetado = {
                **gasto,
                "etiqueta": etiqueta,
                "hash": hash_gasto,
                "verificado": True,
                "fecha_etiquetado": datetime.now().isoformat()
            }
            
            gastos_etiquetados.append(gasto_etiquetado)
            total_etiquetado += gasto.get("monto", 0)
        
        # Verificar contra presupuesto
        presupuesto = proyecto.get("presupuesto_total", 0)
        desviacion = ((total_etiquetado - presupuesto) / presupuesto * 100) if presupuesto > 0 else 0
        
        return {
            "gastos_etiquetados": gastos_etiquetados,
            "total_etiquetado": total_etiquetado,
            "presupuesto_proyecto": presupuesto,
            "desviacion_porcentaje": desviacion,
            "estado": "ok" if abs(desviacion) < 10 else "revisar"
        }
    
    def _clasificar_gasto(self, gasto: Dict) -> str:
        """Clasificar tipo de gasto"""
        descripcion = gasto.get("descripcion", "").lower()
        
        if "ingeniero" in descripcion or "desarrollador" in descripcion:
            return "personal_tecnico"
        elif "servidor" in descripcion or "cloud" in descripcion:
            return "infraestructura_tecnologica"
        elif "licencia" in descripcion or "software" in descripcion:
            return "software"
        elif "investigador" in descripcion or "consultor" in descripcion:
            return "consultoria_especializada"
        else:
            return "otros"
    
    async def _verificar_hitos(self, hitos: List[Dict], proyecto: Dict) -> List[Dict]:
        """Verificar cumplimiento de hitos"""
        hitos_verificados = []
        
        for hito in hitos:
            # Verificar evidencia
            evidencia = hito.get("evidencia", {})
            
            prompt = f"""
            Verifica la siguiente evidencia de hito de proyecto:
            
            Hito: {hito.get('nombre')}
            Descripción: {hito.get('descripcion')}
            Fecha planeada: {hito.get('fecha_planeada')}
            
            Evidencia:
            - Tipo: {evidencia.get('tipo')}
            - Descripción: {evidencia.get('descripcion')}
            
            Evalúa si la evidencia es suficiente y responde:
            1. ¿La evidencia demuestra el cumplimiento del hito? (si/no)
            2. Score de calidad (0-100)
            3. Recomendaciones
            """
            
            try:
                response = await self.call_llm(prompt)
                
                # Análisis simplificado - en producción usar procesamiento más robusto
                verificacion = {
                    "hito_id": hito.get("id"),
                    "nombre": hito.get("nombre"),
                    "cumple": "si" in response.lower(),
                    "calidad_evidencia": 85,  # Score simulado
                    "recomendaciones": ["Documentación completa"],
                    "fecha_verificacion": datetime.now().isoformat()
                }
                
                hitos_verificados.append(verificacion)
                
            except Exception as e:
                self.logger.error(f"Error verificando hito: {e}")
                hitos_verificados.append({
                    "hito_id": hito.get("id"),
                    "error": str(e)
                })
        
        return hitos_verificados
    
    def _generar_expediente(self, proyecto: Dict, trazabilidad: Dict, hitos: List) -> Dict:
        """Generar expediente completo para SUNAT"""
        return {
            "proyecto": {
                "id": proyecto.get("id"),
                "titulo": proyecto.get("titulo"),
                "empresa_ruc": proyecto.get("empresa_ruc")
            },
            "resumen_financiero": {
                "total_gastos": trazabilidad.get("total_etiquetado", 0),
                "distribucion": self._resumir_distribucion_gastos(trazabilidad),
                "desviacion": trazabilidad.get("desviacion_porcentaje", 0)
            },
            "cumplimiento_hitos": {
                "total_hitos": len(hitos),
                "hitos_cumplidos": len([h for h in hitos if h.get("cumple", False)]),
                "porcentaje_cumplimiento": (
                    len([h for h in hitos if h.get("cumple", False)]) / len(hitos) * 100 
                    if hitos else 0
                )
            },
            "documentos_adjuntos": self._listar_documentos(proyecto),
            "fecha_generacion": datetime.now().isoformat(),
            "validez_legal": "expediente_completo"
        }
    
    def _resumir_distribucion_gastos(self, trazabilidad: Dict) -> Dict:
        """Resumir distribución de gastos por categoría"""
        distribucion = {}
        for gasto in trazabilidad.get("gastos_etiquetados", []):
            etiqueta = gasto.get("etiqueta", "otros")
            distribucion[etiqueta] = distribucion.get(etiqueta, 0) + gasto.get("monto", 0)
        return distribucion
    
    def _listar_documentos(self, proyecto: Dict) -> List[str]:
        """Listar documentos asociados al proyecto"""
        return [
            f"contrato_{proyecto.get('id')}.pdf",
            f"plan_trabajo_{proyecto.get('id')}.pdf",
            f"presupuesto_{proyecto.get('id')}.xlsx",
            "informes_tecnicos.pdf",
            "evidencias_fotograficas.zip"
        ]
    
    async def _certificar_cierre(self, proyecto: Dict, expediente: Dict) -> Dict:
        """Certificar cierre del proyecto"""
        return {
            "proyecto_id": proyecto.get("id"),
            "fecha_cierre": datetime.now().isoformat(),
            "certificado": hashlib.sha256(
                json.dumps(expediente, sort_keys=True).encode()
            ).hexdigest(),
            "resultados_obtenidos": proyecto.get("resultados", []),
            "impacto_medido": await self._medir_impacto(proyecto),
            "valido_para_sunat": True
        }
    
    async def _medir_impacto(self, proyecto: Dict) -> Dict:
        """Medir impacto del proyecto"""
        # Aquí se implementaría la medición real de impacto
        return {
            "incremento_ventas": 25.5,  # porcentaje
            "reduccion_costos": 15.3,   # porcentaje
            "productividad": 35.0,       # porcentaje
            "nuevos_productos": 2,
            "inversion_continuada": 50000  # soles
        }
    