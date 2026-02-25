import logging
import os
import json
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

# Configuración de OpenAI para Embeddings
client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def get_embedding(text: str):
    """Genera un embedding para el texto usando OpenAI."""
    try:
        response = await client.embeddings.create(
            input=text,
            model="text-embedding-3-small"
        )
        return response.data[0].embedding
    except Exception as e:
        logger.error(f"Error generando embedding: {e}")
        return None

async def query_knowledge_base(query: str):
    """
    Realiza una búsqueda semántica en la base de datos de conocimiento.
    En una implementación completa, esto conectaría con Supabase pgvector.
    """
    logger.info(f"Buscando en base de conocimientos: {query}")
    
    # Simulación de recuperación de contexto (RAG)
    # Aquí iría el código para buscar el embedding en Supabase
    
    # Mock de respuestas basadas en el prompt
    knowledge_data = {
        "reembolso": "Nuestra política de reembolso permite devoluciones hasta 30 días después de la compra con el recibo original.",
        "horario": "Nuestro horario de atención es de lunes a viernes, de 9:00 AM a 6:00 PM.",
        "envío": "Los pedidos nacionales tardan de 3 a 5 días hábiles. Los internacionales pueden tardar hasta 15 días.",
        "precio": "Los precios de nuestros servicios varían según el plan. El plan Básico cuesta $20/mes y el Premium $50/mes."
    }
    
    # Búsqueda simple por palabra clave para el prototipo
    for key, value in knowledge_data.items():
        if key in query.lower():
            return value
            
    return "Lo siento, no encontré información específica sobre eso en los manuales, pero puedo ayudarte con el estado de tu pedido o agendar una cita."
