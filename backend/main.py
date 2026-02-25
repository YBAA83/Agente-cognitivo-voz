import os
import json
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Configuración de logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

# Puerto para el servidor
PORT = int(os.getenv("PORT", 5050))

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Aquí se pueden inicializar clientes (OpenAI, Supabase, etc.)
    logger.info("Iniciando Agente Cognitivo de Voz...")
    yield
    logger.info("Cerrando Agente Cognitivo de Voz...")

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", response_class=HTMLResponse)
async def index():
    try:
        with open("dashboard.html", "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Error cargando dashboard: {e}")
        return "<h1>Error cargando Dashboard</h1>"

@app.api_route("/incoming-call", methods=["GET", "POST"])
async def incoming_call(request: Request):
    """Maneja llamadas entrantes de Twilio y devuelve TwiML para iniciar el Media Stream."""
    from twilio.twiml.voice_response import VoiceResponse, Connect, Stream
    
    response = VoiceResponse()
    # Una pequeña pausa y saludo antes de conectar el stream
    response.say("Hola, bienvenido al soporte inteligente. En un momento te atenderé.")
    response.pause(length=1)
    
    host = request.url.hostname
    # Twilio se conectará a este WebSocket para el audio en tiempo real
    connect = Connect()
    connect.stream(url=f"wss://{host}/media-stream")
    response.append(connect)
    
    return Response(content=str(response), media_type="text/xml")

@app.websocket("/media-stream")
async def handle_media_stream_websocket(websocket: WebSocket):
    """Punto de entrada para el stream de audio de Twilio."""
    from voice_processor import handle_media_stream
    await handle_media_stream(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
