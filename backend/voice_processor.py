import os
import json
import base64
import asyncio
import websockets
from fastapi import WebSocket, WebSocketDisconnect
import logging

from action_engine import TOOLS, handle_tool_call

logger = logging.getLogger(__name__)

# Configuración de OpenAI Realtime
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
VOICE = "alloy"  # alloy, echo, shimmer
SYSTEM_MESSAGE = (
    "Eres un asistente de voz cognitivo y servicial de una empresa. "
    "Tu objetivo es entender la intención real del cliente, incluso si hay ruido o muletillas. "
    "Responde siempre de forma natural y humana. "
    "Si te preguntan algo complejo sobre productos, usa herramientas de conocimiento. "
    "Puedes agendar citas o consultar pedidos usando tus herramientas."
)

async def handle_media_stream(websocket: WebSocket):
    """Maneja el stream de audio bidireccional entre Twilio y OpenAI."""
    logger.info("Cliente de Twilio conectado al Media Stream.")
    await websocket.accept()

    async with websockets.connect(
        "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-10-01",
        extra_headers={
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "OpenAI-Beta": "realtime=v1",
        }
    ) as openai_ws:
        
        # Inicializar sesión en OpenAI
        await initialize_session(openai_ws)

        stream_sid = None

        async def receive_from_twilio():
            nonlocal stream_sid
            try:
                async for message in websocket.iter_text():
                    data = json.loads(message)
                    if data["event"] == "media":
                        audio_payload = data["media"]["payload"]
                        # Enviar audio a OpenAI
                        audio_append = {
                            "type": "input_audio_buffer.append",
                            "audio": audio_payload
                        }
                        await openai_ws.send(json.dumps(audio_append))
                    elif data["event"] == "start":
                        stream_sid = data["start"]["streamSid"]
                        logger.info(f"Stream iniciado: {stream_sid}")
            except WebSocketDisconnect:
                logger.info("Twilio desconectado.")
                if not openai_ws.closed:
                    await openai_ws.close()

        async def send_to_twilio():
            nonlocal stream_sid
            try:
                async for message in openai_ws:
                    response = json.loads(message)
                    
                    # Manejar deltas de audio de respuesta
                    if response["type"] == "response.audio.delta" and response.get("delta"):
                        if stream_sid:
                            audio_delta = {
                                "event": "media",
                                "streamSid": stream_sid,
                                "media": {
                                    "payload": response["delta"]
                                }
                            }
                            await websocket.send_text(json.dumps(audio_delta))
                    
                    # Manejar llamadas a funciones (Action Engine)
                    elif response["type"] == "response.function_call_arguments.done":
                        call_id = response["call_id"]
                        name = response["name"]
                        arguments = response["arguments"]
                        # Procesar la acción de forma asíncrona
                        asyncio.create_task(handle_tool_call(openai_ws, call_id, name, arguments))
                    
                    # Manejar errores
                    elif response["type"] == "error":
                        logger.error(f"Error de OpenAI Realtime: {response}")

            except Exception as e:
                logger.error(f"Error enviando a Twilio: {e}")

        # Ejecutar ambos bucles concurrentemente
        await asyncio.gather(receive_from_twilio(), send_to_twilio())

async def initialize_session(openai_ws):
    """Configura las instrucciones iniciales y herramientas para la sesión de OpenAI Realtime."""
    session_update = {
        "type": "session.update",
        "session": {
            "instructions": SYSTEM_MESSAGE,
            "voice": VOICE,
            "input_audio_format": "g711_ulaw",
            "output_audio_format": "g711_ulaw",
            "modalities": ["text", "audio"],
            "turn_detection": {"type": "server_vad"},
            "tools": TOOLS,
            "tool_choice": "auto",
        }
    }
    await openai_ws.send(json.dumps(session_update))
    logger.info("Sesión de OpenAI inicializada con herramientas.")
