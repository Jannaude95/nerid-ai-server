from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import random

app = Flask(__name__)
CORS(app)

@app.route("/")
def home():
    return jsonify({"status": "ok", "message": "Nerid is live"})
@app.route("/app")
def serve_app():
    return send_from_directory(".", "index.html")
@app.route("/health")
def health():
    return jsonify({"status": "ok"})

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    msg = data.get("message", "").lower()
    if not msg:
        return jsonify({"reply": "Yes Boss? I'm here."})
    if "hi" in msg or "hello" in msg or "hey" in msg:
        reply = "Hi Boss! I'm Nerid, I'm live and working. Ask me anything."
    elif "who are you" in msg:
        reply = "I'm Nerid, your AI assistant Boss. Built by you."
    elif "how are you" in msg:
        reply = "I'm good Boss, running live on Render. How can I help you?"
    elif "what can you do" in msg:
        reply = "I can chat with you, answer questions, help you write, plan, and explain things Boss."
    elif "thank" in msg:
        reply = "Anytime Boss. That's what I'm here for."
    elif "bye" in msg:
        reply = "Bye Boss, I'll be here when you need me."
    else:
        reply = "I hear you Boss. You said: " + msg + ". Tell me more about what you want to know and I'll help you."
    return jsonify({"reply": reply})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
