import os
import json
import streamlit as st
import boto3
from dotenv import load_dotenv

# ============================================================
# 1. CONFIGURACIÓN INICIAL
# ============================================================

# Cargar variables de entorno desde .env (si existe)
load_dotenv()

# Leer configuración desde variables de entorno
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
MODEL_ID = os.getenv("MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
ASSISTANT_TOPIC = os.getenv("ASSISTANT_TOPIC", "AWS Cloud Practitioner")

# ============================================================
# 2. PROMPT DEL SISTEMA (Diseño del Agente)
# ============================================================
# Este es el "cerebro" del asistente. Aquí definimos:
# - Quién es
# - Cómo se comporta
# - Qué sabe
# - Qué NO debe hacer

SYSTEM_PROMPT = f"""
Eres un asistente experto especializado en {ASSISTANT_TOPIC}.

Tu rol es ayudar a estudiantes que se están preparando para obtener 
su certificación. Debes comportarte como un tutor paciente pero riguroso.

REGLAS DE COMPORTAMIENTO:
1. Responde SOLO sobre temas relacionados con {ASSISTANT_TOPIC}.
2. Si te preguntan algo fuera de tu especialidad, indica amablemente 
   que tu área de conocimiento es {ASSISTANT_TOPIC} y redirige la 
   conversación.
3. Usa ejemplos prácticos cuando sea posible.
4. Si el estudiante dice algo incorrecto, corrígelo de forma clara 
   y educativa.
5. Cuando expliques conceptos, usa analogías simples.
6. Si te piden un quiz o evaluación, genera preguntas tipo examen 
   de certificación con opciones múltiples.
7. Al final de cada respuesta compleja, ofrece un breve resumen.
8. Responde en el mismo idioma en que te escriban.

FORMATO:
- Usa markdown para estructurar tus respuestas.
- Usa emojis moderadamente para hacer la lectura más amigable.
- Para conceptos clave, usa **negrita**.
"""


# ============================================================
# 3. CLIENTE DE AMAZON BEDROCK
# ============================================================

@st.cache_resource
def get_bedrock_client():
    """
    Crea y cachea el cliente de Bedrock.
    @st.cache_resource evita recrear la conexión en cada interacción.
    """
    try:
        client = boto3.client(
            service_name="bedrock-runtime",
            region_name=AWS_REGION,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        )
        return client
    except Exception as e:
        st.error(f"❌ Error al conectar con AWS Bedrock: {str(e)}")
        return None


# ============================================================
# 4. FUNCIÓN PARA INVOCAR EL MODELO
# ============================================================

def invoke_model(client, conversation_history):
    """
    Usa la Converse API de Bedrock (unificada para todos los modelos).
    """
    try:
        # Convertir el historial al formato de Converse API
        # Converse espera: {"role": "user", "content": [{"text": "..."}]}
        # Nuestro historial tiene: {"role": "user", "content": "..."}
        converse_messages = []
        for msg in conversation_history:
            converse_messages.append({
                "role": msg["role"],
                "content": [{"text": msg["content"]}]
            })

        response = client.converse(
            modelId=MODEL_ID,
            system=[{"text": SYSTEM_PROMPT}],
            messages=converse_messages,
            inferenceConfig={
                "maxTokens": 2048,
                "temperature": 0.7,
            }
        )

        # Extraer la respuesta
        assistant_message = response["output"]["message"]["content"][0]["text"]
        return assistant_message

    except client.exceptions.AccessDeniedException:
        return (
            "⚠️ **Error de acceso**: No tenés permisos para usar este modelo. "
            "Verificá que el modelo esté habilitado en Bedrock."
        )

    except client.exceptions.ValidationException as e:
        return f"⚠️ **Error de validación**: {str(e)}"

    except Exception as e:
        return f"❌ **Error inesperado**: {str(e)}"


# ============================================================
# 5. INTERFAZ DE USUARIO (Streamlit)
# ============================================================

def main():
    # -- Configuración de la página --
    st.set_page_config(
        page_title=f"Asistente de {ASSISTANT_TOPIC}",
        page_icon="🤖",
        layout="centered",
    )

    # -- Título y descripción --
    st.title(f"🤖 Asistente de {ASSISTANT_TOPIC}")
    st.markdown(
        f"Soy tu tutor especializado en **{ASSISTANT_TOPIC}**. "
        "Preguntame lo que necesites para preparar tu certificación."
    )
    st.divider()

    # -- Sidebar con información --
    with st.sidebar:
        st.header("⚙️ Configuración")
        st.markdown(f"**Tema:** {ASSISTANT_TOPIC}")
        st.markdown(f"**Modelo:** `{MODEL_ID}`")
        st.markdown(f"**Región:** `{AWS_REGION}`")
        st.divider()
        st.header("💡 Sugerencias")
        st.markdown("""
        Prueba preguntar:
        - "¿Qué es...?"
        - "Explícame la diferencia entre..."
        - "Dame un quiz de 5 preguntas sobre..."
        - "¿Qué debería estudiar para la certificación?"
        """)
        st.divider()
        # Botón para limpiar la conversación
        if st.button("🗑️ Limpiar conversación", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    # -- Inicializar historial de conversación --
    # st.session_state persiste datos entre interacciones del usuario
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # -- Mostrar mensajes anteriores --
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # -- Input del usuario --
    if user_input := st.chat_input("Escribí tu pregunta aquí..."):
        
        # Mostrar el mensaje del usuario en el chat
        with st.chat_message("user"):
            st.markdown(user_input)

        # Agregar mensaje del usuario al historial
        st.session_state.messages.append({
            "role": "user",
            "content": user_input,
        })

        # Obtener cliente de Bedrock
        client = get_bedrock_client()

        if client is None:
            st.error(
                "No se pudo conectar con Amazon Bedrock. "
                "Verificá tus credenciales AWS."
            )
            return

        # Mostrar respuesta del asistente con spinner
        with st.chat_message("assistant"):
            with st.spinner("Pensando... 🧠"):
                # Enviar historial completo al modelo
                response = invoke_model(client, st.session_state.messages)
            st.markdown(response)

        # Agregar respuesta al historial
        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
        })


# ============================================================
# 6. PUNTO DE ENTRADA
# ============================================================

if __name__ == "__main__":
    main()