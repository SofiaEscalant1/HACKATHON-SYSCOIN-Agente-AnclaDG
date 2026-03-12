# interfaz chatbot #

import streamlit as st
import asyncio
import json
import pandas as pd
import plotly.express as px
from datetime import datetime
from typing import Dict, Any, List
import hashlib
import time

# Configuración de la página
st.set_page_config(
    page_title=" Chatbot AnclaDG",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para el chat
st.markdown("""
<style>
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        display: flex;
        flex-direction: column;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 5px solid #2196f3;
    }
    .bot-message {
        background-color: #f5f5f5;
        border-left: 5px solid #4caf50;
    }
    .phase-badge {
        display: inline-block;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.75rem;
        font-weight: bold;
        margin-right: 0.5rem;
    }
    .phase-1 {
        background-color: #ff9800;
        color: white;
    }
    .phase-2 {
        background-color: #2196f3;
        color: white;
    }
    .phase-3 {
        background-color: #4caf50;
        color: white;
    }
    .stButton button {
        width: 100%;
        border-radius: 20px;
    }
</style>
""", unsafe_allow_html=True)

# Inicializar el estado de la sesión
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'current_phase' not in st.session_state:
    st.session_state.current_phase = 0
if 'empresa_data' not in st.session_state:
    st.session_state.empresa_data = {}
if 'proyecto_data' not in st.session_state:
    st.session_state.proyecto_data = {}
if 'resultados' not in st.session_state:
    st.session_state.resultados = {}
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'waiting_response' not in st.session_state:
    st.session_state.waiting_response = False

class ChatbotLey30309:
    """Chatbot interactivo para el Agente AnclaDG"""
    
    def __init__(self):
        self.phases = {
            1: {
                "name": "🔍 Fase 1: Scouting de Empresas",
                "description": "Identificamos si tu empresa califica para el beneficio",
                "color": "#ff9800",
                "questions": [
                    {
                        "key": "ruc",
                        "question": " Por favor, ingresa el RUC de tu empresa:",
                        "type": "text",
                        "validation": r"^\d{11}$",
                        "error_msg": "El RUC debe tener 11 dígitos numéricos"
                    },
                    {
                        "key": "ventas_anuales",
                        "question": " ¿Cuáles fueron tus ventas anuales en el último año (en soles)?",
                        "type": "number",
                        "min": 0,
                        "max": 10000000,
                        "help": "Ejemplo: 500000 para S/ 500,000"
                    },
                    {
                        "key": "trabajadores",
                        "question": "👥 ¿Cuántos trabajadores tiene tu empresa?",
                        "type": "number",
                        "min": 1,
                        "max": 10,
                        "help": "Número total de empleados"
                    },
                    {
                        "key": "sector",
                        "question": " ¿A qué sector pertenece tu empresa?",
                        "type": "select",
                        "options": ["Agroindustria", "Manufactura", "Tecnología/Fintech", "Logística", "Otro"],
                        "help": "Selecciona el sector principal"
                    },
                    {
                        "key": "antiguedad",
                        "question": " ¿Cuántos años de operación tiene tu empresa?",
                        "type": "number",
                        "min": 1,
                        "max": 50,
                        "help": "Años desde la constitución"
                    }
                ]
            },
            2: {
                "name": " Fase 2: Evaluación de Proyecto I+D",
                "description": "Analizamos tu proyecto según criterios CONCYTEC",
                "color": "#2196f3",
                "questions": [
                    {
                        "key": "titulo_proyecto",
                        "question": " ¿Cuál es el título de tu proyecto de innovación?",
                        "type": "text",
                        "help": "Ej: 'Sistema IoT para trazabilidad de productos agrícolas'"
                    },
                    {
                        "key": "descripcion",
                        "question": " Describe brevemente tu proyecto:",
                        "type": "textarea",
                        "help": "Explica qué problema resuelve y cómo"
                    },
                    {
                        "key": "objetivos",
                        "question": " ¿Cuáles son los objetivos principales? (separados por coma)",
                        "type": "text",
                        "help": "Ej: Reducir costos 30%, Automatizar inventario, Mejorar trazabilidad"
                    },
                    {
                        "key": "metodologia",
                        "question": " ¿Qué metodología usarás?",
                        "type": "select",
                        "options": ["Scrum/Ágil", "Waterfall", "Design Thinking", "Lean Startup", "Investigación pura"],
                        "help": "Selecciona la metodología principal"
                    },
                    {
                        "key": "presupuesto",
                        "question": " ¿Cuál es el presupuesto estimado del proyecto?",
                        "type": "number",
                        "min": 10000,
                        "max": 1000000,
                        "help": "En soles (mínimo S/ 10,000)"
                    },
                    {
                        "key": "duracion",
                        "question": " ¿Duración estimada en meses?",
                        "type": "number",
                        "min": 3,
                        "max": 36,
                        "help": "Entre 3 y 36 meses"
                    }
                ]
            },
            3: {
                "name": " Fase 3: Compliance y Auditoría",
                "description": "Registramos gastos y generamos tu expediente",
                "color": "#4caf50",
                "questions": [
                    {
                        "key": "gastos",
                        "question": " Ingresa los gastos del proyecto (formato: concepto|monto|fecha)",
                        "type": "repeated",
                        "template": {
                            "concepto": "text",
                            "monto": "number",
                            "fecha": "date"
                        },
                        "help": "Ej: Servicios de ingeniero|8000|2024-01-15"
                    },
                    {
                        "key": "hitos",
                        "question": " Registra los hitos completados (formato: nombre|descripción|fecha)",
                        "type": "repeated",
                        "help": "Ej: MVP desarrollado|Versión beta lista|2024-03-15"
                    },
                    {
                        "key": "evidencias",
                        "question": "📎 Sube evidencias del proyecto (fotos, documentos, etc.)",
                        "type": "file_upload",
                        "multiple": True,
                        "help": "Sube fotos, PDFs o capturas de pantalla"
                    }
                ]
            }
        }
    
    def process_input(self, phase: int, answers: Dict) -> Dict:
        """Procesar respuestas y ejecutar lógica del agente"""
        
        if phase == 1:
            return self._process_phase1(answers)
        elif phase == 2:
            return self._process_phase2(answers)
        elif phase == 3:
            return self._process_phase3(answers)
        else:
            return {"error": "Fase no válida"}
    
    def _process_phase1(self, answers: Dict) -> Dict:
        """Procesar Fase 1: Scouting"""
        
        # Calcular UIT
        uit_value = 5150
        ventas_uit = answers.get('ventas_anuales', 0) / uit_value
        
        # Evaluar elegibilidad básica
        elegible = (
            ventas_uit < 150 and
            answers.get('trabajadores', 0) < 10 and
            answers.get('antiguedad', 0) >= 2
        )
        
        # Calcular score de madurez digital (simulado)
        score_madurez = min(answers.get('antiguedad', 0) * 10, 100)
        
        # Calcular score de potencial
        score_ventas = min((ventas_uit / 150) * 100, 100)
        score_potencial = (score_madurez * 0.4 + score_ventas * 0.6)
        
        # Generar recomendación
        if score_potencial >= 80:
            recomendacion = " ALTO POTENCIAL: Tu empresa es ideal para el beneficio"
            siguiente_paso = "Continúa a la Fase 2 para evaluar tu proyecto"
        elif score_potencial >= 60:
            recomendacion = " POTENCIAL MEDIO: Puedes aplicar con algunas mejoras"
            siguiente_paso = "Recomendamos fortalecer tu madurez digital"
        else:
            recomendacion = " BAJO POTENCIAL: Necesitas maduración operativa"
            siguiente_paso = "Te contactaremos con asesores para mejorar"
        
        return {
            "fase": 1,
            "resultados": {
                "elegible": elegible,
                "ventas_uit": round(ventas_uit, 2),
                "score_madurez": score_madurez,
                "score_potencial": round(score_potencial, 2),
                "recomendacion": recomendacion,
                "siguiente_paso": siguiente_paso
            },
            "detalles": {
                "cumple_ventas": ventas_uit < 150,
                "cumple_trabajadores": answers.get('trabajadores', 0) < 10,
                "cumple_antiguedad": answers.get('antiguedad', 0) >= 2
            }
        }
    
    def _process_phase2(self, answers: Dict) -> Dict:
        """Procesar Fase 2: Evaluación I+D"""
        
        # Evaluar criterios CONCYTEC (simulado)
        criterios = {
            "novedoso": len(answers.get('descripcion', '')) > 50,
            "creativo": any(word in answers.get('descripcion', '').lower() 
                          for word in ['innovador', 'nuevo', 'creativo', 'original']),
            "incierto": 'riesgo' in answers.get('descripcion', '').lower() or 'inciert' in answers.get('descripcion', '').lower(),
            "sistematico": answers.get('metodologia') != 'Seleccionar',
            "transferible": 'resultados' in answers.get('descripcion', '').lower() or 'escalable' in answers.get('descripcion', '').lower()
        }
        
        elegible = all(criterios.values())
        score = sum(criterios.values()) / len(criterios) * 100
        
        # Beneficio tributario estimado
        beneficio = answers.get('presupuesto', 0) * 2.15
        
        return {
            "fase": 2,
            "resultados": {
                "elegible": elegible,
                "score_concytec": round(score, 2),
                "beneficio_estimado": round(beneficio, 2),
                "criterios": criterios,
                "recomendaciones": self._generar_recomendaciones(criterios)
            }
        }
    
    def _process_phase3(self, answers: Dict) -> Dict:
        """Procesar Fase 3: Compliance"""
        
        # Generar hash único para el expediente
        expediente_id = hashlib.md5(
            f"{answers}_{datetime.now()}".encode()
        ).hexdigest()[:8]
        
        return {
            "fase": 3,
            "resultados": {
                "expediente_id": expediente_id,
                "fecha_generacion": datetime.now().isoformat(),
                "estado": "completado",
                "documentos": [
                    "expediente_auditoria.pdf",
                    "reporte_financiero.xlsx",
                    "evidencias_proyecto.zip"
                ],
                "mensaje": " ¡Expediente generado exitosamente! Descarga los documentos para presentar a SUNAT"
            }
        }
    
    def _generar_recomendaciones(self, criterios: Dict) -> List[str]:
        """Generar recomendaciones basadas en criterios no cumplidos"""
        recomendaciones = []
        
        if not criterios.get('novedoso', False):
            recomendaciones.append(" Incluir referencias a conocimiento nuevo o adaptación innovadora")
        if not criterios.get('creativo', False):
            recomendaciones.append(" Añadir elementos creativos que diferencien tu solución")
        if not criterios.get('incierto', False):
            recomendaciones.append(" Documentar los riesgos técnicos y de mercado")
        if not criterios.get('sistematico', False):
            recomendaciones.append(" Desarrollar un plan de trabajo detallado con hitos")
        if not criterios.get('transferible', False):
            recomendaciones.append(" Definir cómo los resultados podrán ser transferidos o escalados")
        
        return recomendaciones

# Inicializar el chatbot
chatbot = ChatbotLey30309()

# Sidebar con información
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/chatbot.png", width=80)
    st.title(" Ley 30056") # aqui hablar de los requisitos para ser considerada micro emprpresa y beneficios #
    st.markdown("---")
    
    # Progreso del usuario
    st.subheader(" Tu Progreso")
    progress = st.session_state.current_phase / 3
    st.progress(progress)
    
    fases_completadas = [f for f in range(1, st.session_state.current_phase + 1)]
    for fase in range(1, 4):
        if fase in fases_completadas:
            st.success(f" {chatbot.phases[fase]['name']}")
        else:
            st.info(f" {chatbot.phases[fase]['name']}")
    
    st.markdown("---")
    
    # Beneficios de la ley
    with st.expander("ℹ ¿Qué es la Ley 30309?"):
        st.markdown("""
        -  Deducción del **215%** en gastos de I+D
        -  Para micro y pequeñas empresas
        -  Proyectos de innovación tecnológica
        -  Válido ante SUNAT
        """)
    
    # Botón para reiniciar
    if st.button(" Nueva Evaluación"):
        st.session_state.messages = []
        st.session_state.current_phase = 0
        st.session_state.empresa_data = {}
        st.session_state.proyecto_data = {}
        st.session_state.resultados = {}
        st.rerun()

# Área principal del chat
st.title(" Chatbot - Agente AnclaDG")
st.markdown("---")

# Contenedor del chat
chat_container = st.container()

with chat_container:
    # Mensaje de bienvenida inicial
    if not st.session_state.messages:
        welcome_msg = {
            "role": "bot",
            "content": """
             **¡Hola! Soy tu asistente virtual para la Ley 30309**
            
            Te guiaré a través de las 3 fases para acceder al beneficio tributario del **215%** en proyectos de I+D.
            
            **¿Qué vamos a hacer?**
            
             **Fase 1:** Verificar si tu empresa califica
             **Fase 2:** Evaluar tu proyecto de innovación
             **Fase 3:** Generar tu expediente para SUNAT
            
            ¿Listo para comenzar? **Escribe "comenzar"** o haz clic en el botón de abajo.
            """,
            "timestamp": datetime.now().strftime("%H:%M")
        }
        st.session_state.messages.append(welcome_msg)
        
        # Botón de inicio rápido
        col1, col2, col3 = st.columns(3)
        with col2:
            if st.button(" Comenzar Evaluación", use_container_width=True):
                st.session_state.messages.append({
                    "role": "user",
                    "content": "comenzar",
                    "timestamp": datetime.now().strftime("%H:%M")
                })
                st.session_state.current_phase = 1
                st.rerun()
    
    # Mostrar historial de mensajes
    for msg in st.session_state.messages:
        with st.chat_message("user" if msg["role"] == "user" else "assistant"):
            # Mostrar badge de fase si aplica
            if "fase" in msg:
                fase_num = msg["fase"]
                fase_name = chatbot.phases[fase_num]["name"].split(":")[0]
                st.markdown(f"<span class='phase-badge phase-{fase_num}'>{fase_name}</span>", 
                          unsafe_allow_html=True)
            
            st.markdown(msg["content"])
            if "resultados" in msg:
                with st.expander(" Ver resultados detallados"):
                    st.json(msg["resultados"])
            
            st.caption(f" {msg['timestamp']}")
    
    # Si estamos en una fase activa y no esperando respuesta
    if st.session_state.current_phase > 0 and not st.session_state.waiting_response:
        
        phase = st.session_state.current_phase
        phase_info = chatbot.phases[phase]
        
        # Mostrar pregunta de la fase actual
        if phase <= 3:
            st.info(f"**{phase_info['name']}** - {phase_info['description']}")
            
            # Crear formulario según la fase
            with st.form(key=f"phase_{phase}_form"):
                
                if phase == 1:
                    # Formulario Fase 1
                    ruc = st.text_input(" RUC", placeholder="12345678901", max_chars=11)
                    ventas = st.number_input(" Ventas anuales (S/)", min_value=0, step=1000)
                    trabajadores = st.number_input(" Número de trabajadores", min_value=1, max_value=10, step=1)
                    sector = st.selectbox(" Sector", ["Agroindustria", "Manufactura", "Tecnología", "Logística", "Otro"])
                    antiguedad = st.number_input(" Años de operación", min_value=1, max_value=50, step=1)
                    
                    submitted = st.form_submit_button("🔍 Evaluar mi empresa", use_container_width=True)
                    
                    if submitted:
                        answers = {
                            "ruc": ruc,
                            "ventas_anuales": ventas,
                            "trabajadores": trabajadores,
                            "sector": sector,
                            "antiguedad": antiguedad
                        }
                        
                        # Procesar respuesta
                        resultado = chatbot.process_input(phase, answers)
                        
                        # Guardar en sesión
                        st.session_state.empresa_data = answers
                        st.session_state.resultados[phase] = resultado
                        
                        # Mensaje del usuario
                        st.session_state.messages.append({
                            "role": "user",
                            "content": f" Datos de mi empresa:\n- RUC: {ruc}\n- Ventas: S/ {ventas:,}\n- Trabajadores: {trabajadores}\n- Sector: {sector}\n- Antigüedad: {antiguedad} años",
                            "timestamp": datetime.now().strftime("%H:%M"),
                            "fase": phase
                        })
                        
                        # Mensaje del bot con resultados
                        if resultado["resultados"]["elegible"]:
                            msg_content = f"""
                             **¡Excelente noticias! Tu empresa CALIFICA para el beneficio.**
                            
                            **Resultados:**
                            - Score de potencial: {resultado['resultados']['score_potencial']}/100
                            - Ventas en UIT: {resultado['resultados']['ventas_uit']} (máx 150)
                            
                            {resultado['resultados']['recomendacion']}
                            
                            ¿Quieres continuar con la **Fase 2** y evaluar tu proyecto?
                            """
                        else:
                            msg_content = f"""
                             **Evaluación completada**
                            
                            **Resultados:**
                            - Score de potencial: {resultado['resultados']['score_potencial']}/100
                            
                            {resultado['resultados']['recomendacion']}
                            
                            {resultado['resultados']['siguiente_paso']}
                            """
                        
                        st.session_state.messages.append({
                            "role": "bot",
                            "content": msg_content,
                            "timestamp": datetime.now().strftime("%H:%M"),
                            "fase": phase,
                            "resultados": resultado
                        })
                        
                        # Avanzar a siguiente fase si es elegible
                        if resultado["resultados"]["elegible"]:
                            st.session_state.current_phase = 2
                        else:
                            st.session_state.current_phase = 0
                        
                        st.rerun()
                
                elif phase == 2 and st.session_state.empresa_data:
                    # Formulario Fase 2
                    titulo = st.text_input(" Título del proyecto", 
                                          placeholder="Ej: Sistema IoT para trazabilidad de productos")
                    descripcion = st.text_area(" Descripción del proyecto",
                                              placeholder="Explica el problema que resuelve y la solución tecnológica...",
                                              height=150)
                    objetivos = st.text_input(" Objetivos (separados por coma)",
                                             placeholder="Reducir costos 30%, Automatizar inventario, Mejorar calidad")
                    metodologia = st.selectbox(" Metodología", 
                                              ["Scrum/Ágil", "Design Thinking", "Lean Startup", "Investigación aplicada"])
                    presupuesto = st.number_input(" Presupuesto (S/)", min_value=10000, step=10000)
                    duracion = st.number_input(" Duración (meses)", min_value=3, max_value=36, step=1)
                    
                    submitted = st.form_submit_button(" Evaluar proyecto", use_container_width=True)
                    
                    if submitted:
                        answers = {
                            "titulo_proyecto": titulo,
                            "descripcion": descripcion,
                            "objetivos": objetivos.split(','),
                            "metodologia": metodologia,
                            "presupuesto": presupuesto,
                            "duracion": duracion
                        }
                        
                        resultado = chatbot.process_input(phase, answers)
                        st.session_state.proyecto_data = answers
                        st.session_state.resultados[phase] = resultado
                        
                        # Mensaje del usuario
                        st.session_state.messages.append({
                            "role": "user",
                            "content": f" Mi proyecto:\n- Título: {titulo}\n- Presupuesto: S/ {presupuesto:,}\n- Duración: {duracion} meses",
                            "timestamp": datetime.now().strftime("%H:%M"),
                            "fase": phase
                        })
                        
                        if resultado["resultados"]["elegible"]:
                            msg_content = f"""
                             **¡Tu proyecto CALIFICA como I+D según CONCYTEC!**
                            
                            **Resultados:**
                            - Score CONCYTEC: {resultado['resultados']['score_concytec']}/100
                            - Beneficio estimado: **S/ {resultado['resultados']['beneficio_estimado']:,.2f}**
                            
                            **Criterios cumplidos:**
                            {chr(10).join([f" {k}" for k, v in resultado['resultados']['criterios'].items() if v])}
                            
                            ¿Continuamos con la **Fase 3** para generar tu expediente?
                            """
                        else:
                            msg_content = f"""
                             **Evaluación de proyecto completada**
                            
                            Score CONCYTEC: {resultado['resultados']['score_concytec']}/100
                            
                            **Recomendaciones para mejorar:**
                            {chr(10).join([f" {r}" for r in resultado['resultados']['recomendaciones']])}
                            
                            ¿Quieres ajustar tu proyecto o continuar igual?
                            """
                        
                        st.session_state.messages.append({
                            "role": "bot",
                            "content": msg_content,
                            "timestamp": datetime.now().strftime("%H:%M"),
                            "fase": phase,
                            "resultados": resultado
                        })
                        
                        if resultado["resultados"]["elegible"]:
                            st.session_state.current_phase = 3
                        else:
                            # Opción de reintentar
                            st.session_state.current_phase = 2
                        
                        st.rerun()
                
                elif phase == 3 and st.session_state.proyecto_data:
                    # Formulario Fase 3
                    st.markdown("### 📎 Registro de gastos e hitos")
                    
                    # Gastos
                    with st.expander(" Agregar gastos", expanded=True):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            concepto = st.text_input("Concepto", key="gasto_concepto")
                        with col2:
                            monto = st.number_input("Monto (S/)", min_value=0, key="gasto_monto")
                        with col3:
                            fecha = st.date_input("Fecha", key="gasto_fecha")
                        
                        if st.button(" Agregar gasto", key="add_gasto"):
                            if 'gastos_temp' not in st.session_state:
                                st.session_state.gastos_temp = []
                            st.session_state.gastos_temp.append({
                                "concepto": concepto,
                                "monto": monto,
                                "fecha": fecha.strftime("%Y-%m-%d")
                            })
                            st.success(" Gasto agregado")
                    
                    # Lista de gastos temporales
                    if 'gastos_temp' in st.session_state and st.session_state.gastos_temp:
                        st.markdown("**Gastos registrados:**")
                        for i, g in enumerate(st.session_state.gastos_temp):
                            st.text(f"{i+1}. {g['concepto']} - S/ {g['monto']:,.2f} - {g['fecha']}")
                    
                    # Hitos
                    with st.expander(" Agregar hitos"):
                        col1, col2 = st.columns(2)
                        with col1:
                            hito_nombre = st.text_input("Nombre del hito", key="hito_nombre")
                        with col2:
                            hito_desc = st.text_input("Descripción", key="hito_desc")
                        
                        if st.button(" Agregar hito", key="add_hito"):
                            if 'hitos_temp' not in st.session_state:
                                st.session_state.hitos_temp = []
                            st.session_state.hitos_temp.append({
                                "nombre": hito_nombre,
                                "descripcion": hito_desc,
                                "fecha": datetime.now().strftime("%Y-%m-%d")
                            })
                            st.success(" Hito agregado")
                    
                    # Evidencias
                    with st.expander("📎 Subir evidencias"):
                        evidencias = st.file_uploader(
                            "Selecciona archivos (fotos, PDFs, etc.)",
                            accept_multiple_files=True,
                            type=['png', 'jpg', 'jpeg', 'pdf', 'docx']
                        )
                    
                    submitted = st.form_submit_button(" Generar expediente final", use_container_width=True)
                    
                    if submitted:
                        answers = {
                            "gastos": st.session_state.get('gastos_temp', []),
                            "hitos": st.session_state.get('hitos_temp', []),
                            "evidencias": [f.name for f in evidencias] if evidencias else []
                        }
                        
                        resultado = chatbot.process_input(phase, answers)
                        st.session_state.resultados[phase] = resultado
                        
                        # Mensaje del usuario
                        st.session_state.messages.append({
                            "role": "user",
                            "content": f" Completando Fase 3 con {len(answers['gastos'])} gastos y {len(answers['hitos'])} hitos",
                            "timestamp": datetime.now().strftime("%H:%M"),
                            "fase": phase
                        })
                        
                        # Mensaje de éxito final
                        msg_content = f"""
                         **¡PROCESO COMPLETADO EXITOSAMENTE!**
                        
                        **Expediente generado:** {resultado['resultados']['expediente_id']}
                        
                        **Documentos disponibles:**
                        {chr(10).join([f" {doc}" for doc in resultado['resultados']['documentos']])}
                        
                        **Próximos pasos:**
                        1. Descarga el expediente completo
                        2. Presenta a SUNAT junto con tu declaración jurada
                        3. Beneficio estimado: **S/ {st.session_state.proyecto_data.get('presupuesto', 0) * 2.15:,.2f}**
                        
                        ¿Necesitas ayuda con algo más?
                        """
                        
                        st.session_state.messages.append({
                            "role": "bot",
                            "content": msg_content,
                            "timestamp": datetime.now().strftime("%H:%M"),
                            "fase": phase,
                            "resultados": resultado
                        })
                        
                        # Finalizar
                        st.session_state.current_phase = 0
                        
                        # Botones de descarga
                        col1, col2 = st.columns(2)
                        with col1:
                            st.download_button(
                                " Descargar Expediente",
                                data=json.dumps(resultado, indent=2),
                                file_name=f"expediente_{resultado['resultados']['expediente_id']}.json",
                                mime="application/json"
                            )
                        with col2:
                            st.button(" Nueva evaluación")
                        
                        st.balloons()
                        st.rerun()

# Chat input libre (para preguntas generales)
if st.session_state.current_phase == 0:
    prompt = st.chat_input(" Escribe tu pregunta...")
    
    if prompt:
        # Agregar mensaje del usuario
        st.session_state.messages.append({
            "role": "user",
            "content": prompt,
            "timestamp": datetime.now().strftime("%H:%M")
        })
        
        # Respuestas automáticas según keywords
        respuestas = {
            "hola": " ¡Hola! ¿En qué puedo ayudarte con la Ley 30309?",
            "ley": "La Ley 30309 permite deducir el 215% de los gastos en proyectos de I+D. ¿Quieres saber si calificas?",
            "requisitos": "Los requisitos básicos son: ventas <150 UIT, <10 trabajadores, y proyecto de innovación. ¿Te gustaría evaluar tu caso?",
            "contacto": "Puedes contactar a un asesor especializado escribiendo 'asesor'",
            "gracias": " ¡No hay de qué! ¿Necesitas ayuda con algo más?"
        }
        
        # Buscar palabra clave
        respuesta = "Lo siento, no entendí. Puedes preguntar sobre: requisitos, beneficios, o escribir 'comenzar' para iniciar evaluación."
        for key, value in respuestas.items():
            if key in prompt.lower():
                respuesta = value
                break
        
        st.session_state.messages.append({
            "role": "bot",
            "content": respuesta,
            "timestamp": datetime.now().strftime("%H:%M")
        })
        
        st.rerun()

# Pie de página
st.markdown("---")
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(" **Fase 1:** Scouting")
with col2:
    st.markdown(" **Fase 2:** Evaluación I+D")
with col3:
    st.markdown(" **Fase 3:** Compliance")
with col4:
    st.markdown(" **Beneficio:** 215%")