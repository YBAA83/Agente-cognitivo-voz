import logging
import json
from rag_engine import query_knowledge_base

logger = logging.getLogger(__name__)

# Definición de herramientas para OpenAI
TOOLS = [
    {
        "type": "function",
        "name": "check_order_status",
        "description": "Verifica el estado de un pedido en el CRM usando el ID del pedido.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "El ID del pedido a consultar."}
            },
            "required": ["order_id"]
        }
    },
    {
        "type": "function",
        "name": "schedule_appointment",
        "description": "Agenda una cita para el cliente.",
        "parameters": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "Fecha de la cita (ej. 2024-10-30)."},
                "time": {"type": "string", "description": "Hora de la cita (ej. 10:00 AM)."},
                "reason": {"type": "string", "description": "Motivo de la cita."}
            },
            "required": ["date", "time", "reason"]
        }
    },
    {
        "type": "function",
        "name": "search_knowledge_base",
        "description": "Busca en los manuales y políticas de la empresa para responder preguntas complejas.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "La pregunta o término de búsqueda."}
            },
            "required": ["query"]
        }
    }
]

async def execute_tool(name: str, arguments: dict):
    """Ejecuta la lógica de la herramienta y devuelve el resultado."""
    logger.info(f"Ejecutando herramienta: {name} con argumentos: {arguments}")
    
    if name == "check_order_status":
        order_id = arguments.get("order_id")
        # Simulación de consulta a CRM (Salesforce/SAP)
        return {"status": "En camino", "estimated_delivery": "Mañana a las 2:00 PM", "order_id": order_id}
    
    elif name == "schedule_appointment":
        # Simulación de agendamiento
        return {"confirmation": "Cita agendada", "date": arguments.get("date"), "time": arguments.get("time")}
    
    elif name == "search_knowledge_base":
        query = arguments.get("query")
        # Invocación al motor RAG
        result = await query_knowledge_base(query)
        return {"answer": result}
    
    return {"error": "Herramienta no encontrada"}

async def handle_tool_call(openai_ws, call_id, name, arguments_str):
    """Procesa una llamada a herramienta de OpenAI y envía el resultado de vuelta."""
    try:
        arguments = json.loads(arguments_str)
        result = await execute_tool(name, arguments)
        
        # Enviar resultado a OpenAI
        tool_output = {
            "type": "conversation.item.create",
            "item": {
                "type": "function_call_output",
                "call_id": call_id,
                "output": json.dumps(result)
            }
        }
        await openai_ws.send(json.dumps(tool_output))
        
        # Solicitar a OpenAI que genere una respuesta basada en el resultado
        await openai_ws.send(json.dumps({"type": "response.create"}))
        
    except Exception as e:
        logger.error(f"Error procesando herramienta {name}: {e}")
