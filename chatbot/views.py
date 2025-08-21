import json
import asyncio
import websockets
import requests
from django.conf import settings
from django.http import StreamingHttpResponse
from django.shortcuts import render

GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={settings.GEMINI_API_KEY}"
GEMINI_HEADERS = {'Content-Type': 'application/json'}

# --- Vistas para renderizar las plantillas ---
def chat_view(request):
    avatar_url = "https://models.readyplayer.me/687096fa551f5301dc556454.glb?morphTargets=ARKit&textureAtlas=none"
    return render(request, 'chatbot/chat.html', {'avatar_url': avatar_url})

def avatar_embed_view(request):
    avatar_url = "https://models.readyplayer.me/687096fa551f5301dc556454.glb?morphTargets=ARKit&textureAtlas=none"
    return render(request, 'chatbot/embed.html', {'avatar_url': avatar_url})

# --- Vista principal de la lógica de IA ---
async def process_audio_view(request):
    if request.method != 'POST':
        return StreamingHttpResponse("Método no permitido.", status=405)
    
    user_message = request.POST.get('message', 'Hola')
    
    try:
        payload = {"contents": [{"parts": [{"text": user_message}]}]}
        response_gemini = await asyncio.to_thread(requests.post, GEMINI_API_URL, headers=GEMINI_HEADERS, json=payload)
        response_gemini.raise_for_status()
        ai_message_text = response_gemini.json()['candidates'][0]['content']['parts'][0]['text']
    except Exception as e:
        return StreamingHttpResponse(f"Error en Gemini: {e}", status=500)

    async def elevenlabs_generator():
        voice_id = "21m00Tcm4TlvDq8ikWAM"
        uri = f"wss://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream-input?model_id=eleven_multilingual_v2&output_format=pcm_24000&enable_facial_animation=true"
        try:
            async with websockets.connect(uri) as websocket:
                await websocket.send(json.dumps({"text": " ", "voice_settings": {"stability": 0.5, "similarity_boost": 0.8}, "xi_api_key": settings.ELEVENLABS_API_KEY}))
                
                first_packet_data = {"text": ai_message_text}
                yield (json.dumps(first_packet_data) + '\n--frame--\n').encode('utf-8')
                
                await websocket.send(json.dumps({"text": ai_message_text, "try_trigger_generation": True}))
                await websocket.send(json.dumps({"text": ""}))
                while True:
                    message = await websocket.recv()
                    data = json.loads(message)
                    response_packet = {}
                    if data.get("audio"):
                        response_packet["audio"] = data["audio"]
                    if data.get("facial_animation"):
                        response_packet["visemes"] = data["facial_animation"]["frames"]
                    if response_packet:
                        yield (json.dumps(response_packet) + '\n--frame--\n').encode('utf-8')
                    if data.get('isFinal'):
                        break
        except Exception as e:
            print(f"Error en el stream de ElevenLabs: {e}")

    return StreamingHttpResponse(elevenlabs_generator(), content_type="text/plain")