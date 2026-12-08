import asyncio
import base64
import os
import requests
import edge_tts
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Mevcut Google Apps Script Veritabanı & AI Köprüsü
APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbz6Sy57TZbpTN0G-zZOCnSavMRJMiCr5LcRxhhH-tUUpHlcCnWN_qYuQiiBrJSqrEkV/exec"

# Frontend'den gelen ses seçimlerini Microsoft Edge Neural sesleriyle eşleştirir
VOICE_MAP = {
    "Charon": "tr-TR-AhmetNeural",      # Tok, ağırbaşlı ve doğal erkek sesi
    "Fenrir": "tr-TR-AhmetNeural",      # Güçlü erkek sesi
    "Puck": "tr-TR-AhmetNeural",        # Akıcı erkek sesi
    "Kore": "tr-TR-EmelNeural",         # Duru ve sakin kadın sesi
    "Aoede": "tr-TR-EmelNeural",        # Sıcak ve edebi kadın sesi
    "Ahmet": "tr-TR-AhmetNeural",
    "Emel": "tr-TR-EmelNeural"
}

async def synthesize_speech_base64(text: str, voice_key: str, rate: str = "-5%", pitch: str = "-4Hz") -> str:
    voice_name = VOICE_MAP.get(voice_key, "tr-TR-AhmetNeural")
    # Kadın seslerinde perdeyi (pitch) doğal seviyesinde tut
    if "Emel" in voice_name:
        pitch = "+0Hz"
        rate = "+0%"
        
    communicate = edge_tts.Communicate(text, voice_name, rate=rate, pitch=pitch)
    audio_bytes = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
    return base64.b64encode(bytes(audio_bytes)).decode("utf-8")

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "active",
        "service": "Katib Celebi Python & Edge-TTS Motoru",
        "tts_quota": "Sinirsiz"
    })

# Render'ın 15 dakikada bir uyku moduna geçmesini önleyen Ping uç noktası
@app.route("/ping", methods=["GET"])
def ping():
    return "pong", 200

@app.route("/api", methods=["GET", "POST"])
def api_proxy():
    if request.method == "GET":
        action = request.args.get("action", "getInitialData")
        try:
            resp = requests.get(APPS_SCRIPT_URL, params={"action": action}, timeout=25)
            return jsonify(resp.json())
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    data = request.get_json(silent=True) or {}
    action = data.get("action")

    # Ses üretimi doğrudan Render üzerindeki sınırsız Edge-TTS motorundan yapılır
    if action == "speak":
        text = data.get("text", "").strip()
        voice = data.get("voice", "Charon")
        if not text:
            return jsonify({"status": "error", "message": "Seslendirilecek metin boş."}), 400
        try:
            b64_audio = asyncio.run(synthesize_speech_base64(text, voice))
            return jsonify({
                "status": "success",
                "audio": {
                    "data": b64_audio,
                    "mimeType": "audio/mp3"
                }
            })
        except Exception as e:
            return jsonify({"status": "error", "message": "Edge-TTS Hatası: " + str(e)}), 500

    # Diğer tüm veritabanı ve özetleme işlemleri mevcut Apps Script köprüsüne iletilir
    try:
        resp = requests.post(APPS_SCRIPT_URL, json=data, timeout=30)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
