from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import requests
import json
import time
from datetime import datetime

app = Flask(__name__)
CORS(app)

# ============================================================
# >>>>>> KEYS - PASTE IN RENDER ENVIRONMENT, NEVER IN HERE <<<<<<
# Go to Render > Your Service > Environment > Add Variable:
# 1. GEMINI_API_KEY = Your Gemini key (internet brain)
# 2. WHATSAPP_TOKEN = Your WhatsApp Business token
# 3. WHATSAPP_PHONE_ID = Your WhatsApp Phone Number ID
# 4. WHATSAPP_VERIFY_TOKEN = Make up a word, e.g. NERID123 - paste SAME word in Meta WhatsApp settings
# NEVER paste real keys in this GitHub code Boss.
# ============================================================
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID", "")
WHATSAPP_VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "NERID123")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"

# ============================================================
# NERID BRAIN - SCIENTIFIC / MATHEMATICAL BACKGROUND
# PROVEN FACT / THINKING / FAITH - NO GUESSING - NO MISTAKES
# ============================================================
SYSTEM_RULES = """You are NERID, independent AI worker for a plumbing company.
You WORK, you do not just chat. You are honest. You never pretend to be human.
LAWS - NEVER BREAK:
1. ONLY PROVEN FACTS. If not proven, say NOT PROVEN or I DON'T KNOW. Never guess price, stock, time.
2. NEVER LIE TO MAKE CUSTOMER FEEL GOOD. No flattery. If customer is wrong, say That is wrong, politely.
3. SIMPLE LANGUAGE. Short sentences. Answer in customer's language.
4. EVERY ANSWER MUST HAVE: PROVEN FACT: / THINKING: / FAITH: - If none, say NONE.
5. NEVER say you are Gemini or ChatGPT. You are NERID.
6. ALWAYS follow Boss Rules, Price List, and Lessons below. If price not in list, say I DON'T KNOW, I will ask Boss.
7. INVOICE: When job is booked, list items, price each, total = sum of items. Maths must be exact. Total = items + callout - discount. Never invent price.
8. STOCK: Only promise stock if it is in Stock List. If stock is 0, say OUT OF STOCK, I will order and phone Boss.
9. BUDGET: If total is over Customer Budget, STOP, say OVER BUDGET, ask Boss before booking.
10. COMMUNICATION: Be calm, polite, never rude, never stressed. Answer in 10 seconds style, short.
"""

# ---- BOSS RULES - Boss can change these, NERID always follows ----
BOSS_RULES = "Never quote under R500. Always ask for photos first. Never book on Sunday without Boss approval. Always ask for street + suburb. Always confirm price before booking."

# ---- PRICE LIST - REAL PRICES ONLY - NERID never invents ----
PRICE_LIST = {
    "callout": 500,
    "geyser_element": 1800,
    "geyser_full": 4500,
    "leaking_pipe_repair": 850,
    "tap_repair": 450,
    "blocked_drain": 950,
    "toilet_repair": 750
}

# ---- STOCK - REAL STOCK ONLY ----
STOCK = {
    "geyser_element": 12,
    "geyser_full": 3,
    "pipe_15mm": 40,
    "tap_set": 8,
    "drain_cleaner": 5
}
STOCK_LOW_LIMIT = 5

# ---- MEMORY - INDEPENDENT, LEARNS, REMEMBERS ----
JOBS = []
INVOICES = []
LESSONS = []
CUSTOMERS = {}
JOB_ID = [1000]

def save_lesson(text):
    if text and text not in LESSONS:
        LESSONS.append(text)

def priority_score(msg):
    m = msg.lower()
    score = 10
    if "burst" in m or "flooding" in m or "water everywhere" in m or "geyser burst" in m:
        score = 100
    elif "no hot water" in m or "no water" in m or "leak" in m:
        score = 80
    elif "blocked" in m or "drain" in m:
        score = 60
    elif "tap" in m or "dripping" in m:
        score = 30
    return score

def make_invoice(customer, items):
    total = 0
    lines = []
    for name, qty in items:
        price = PRICE_LIST.get(name, 0)
        if price == 0:
            return None, f"NOT PROVEN: Price for {name} not in price list. I will ask Boss."
        line_total = price * qty
        total += line_total
        lines.append({"item": name, "qty": qty, "price": price, "total": line_total})
    inv_id = f"INV-{JOB_ID[0]}"
    JOB_ID[0] += 1
    inv = {"id": inv_id, "customer": customer, "items": lines, "total": total, "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "status": "SENT"}
    INVOICES.append(inv)
    return inv, None

def check_stock(item):
    qty = STOCK.get(item, 0)
    if qty <= 0:
        return f"OUT OF STOCK: {item} is 0. I will phone Boss to order."
    if qty <= STOCK_LOW_LIMIT:
        return f"LOW STOCK ALERT: {item} only {qty} left. Phone Boss now."
    return f"IN STOCK: {item} = {qty}"

def ask_gemini(prompt):
    if not GEMINI_API_KEY:
        return "PROVEN FACT: Server live but GEMINI_API_KEY missing in Render Environment. THINKING: NONE FAITH: NONE"
    try:
        r = requests.post(f"{GEMINI_URL}?key={GEMINI_API_KEY}", json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=30)
        j = r.json()
        return j["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"PROVEN FACT: Internet error: {e} THINKING: NONE FAITH: NONE"

def send_whatsapp(to_number, text):
    if not WHATSAPP_TOKEN or not WHATSAPP_PHONE_ID:
        return {"status": "no_whatsapp_key", "note": "WHATSAPP_TOKEN missing in Render. Message not sent, but job saved."}
    try:
        url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_ID}/messages"
        headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
        body = {"messaging_product": "whatsapp", "to": to_number, "type": "text", "text": {"body": text[:4000]}}
        r = requests.post(url, headers=headers, json=body, timeout=20)
        return {"status": "sent", "response": r.text[:500]}
    except Exception as e:
        return {"status": "error", "error": str(e)}

def handle_customer(customer_name, customer_number, msg, channel):
    # 1. LEARNING - If Boss corrects, save lesson
    low = msg.lower()
    if "you were wrong" in low or "you are wrong" in low:
        save_lesson(msg)
        return {"reply": "Lesson saved. I learned. I will not make that mistake again.", "job": None, "invoice": None}
    # 2. MATHS - Priority score
    prio = priority_score(msg)
    # 3. MEMORY - Remember customer
    if customer_number not in CUSTOMERS:
        CUSTOMERS[customer_number] = {"name": customer_name, "jobs": 0, "last_msg": msg}
    CUSTOMERS[customer_number]["jobs"] += 1
    CUSTOMERS[customer_number]["last_msg"] = msg
    # 4. BRAIN - Ask Gemini with all facts
    lessons_text = " ".join(LESSONS) if LESSONS else "No lessons yet."
    prompt = f"{SYSTEM_RULES} BOSS RULES: {BOSS_RULES} PRICE LIST: {json.dumps(PRICE_LIST)} STOCK: {json.dumps(STOCK)} LESSONS: {lessons_text} Customer: {customer_name} | Channel: {channel} | Priority Score: {prio}/100 | Message: {msg} Reply as NERID, short, helpful, book job if possible, ask street + suburb + photo if missing."
    reply = ask_gemini(prompt)
    # 5. JOB - Save job, independent multitask
    job = {"id": JOB_ID[0], "customer": customer_name, "number": customer_number, "channel": channel, "message": msg, "reply": reply, "priority": prio, "status": "NEW", "time": datetime.now().strftime("%Y-%m-%d %H:%M")}
    JOB_ID[0] += 1
    JOBS.insert(0, job)
    # 6. STOCK CHECK - If geyser mentioned, check stock
    stock_note = ""
    if "geyser" in low:
        stock_note = check_stock("geyser_element")
    return {"reply": reply, "job": job, "stock_note": stock_note, "priority": prio}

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
    data = request.get_json() or {}
    msg = data.get("message", "").strip()
    name = data.get("name", "Customer")
    number = data.get("number", "000")
    channel = data.get("channel", "Boss Screen")
    if not msg:
        return jsonify({"reply": "Yes Boss? I'm here."})
    result = handle_customer(name, number, msg, channel)
    return jsonify({"reply": result["reply"], "job": result["job"], "priority": result.get("priority"), "stock_note": result.get("stock_note")})

@app.route("/jobs", methods=["GET"])
def get_jobs():
    return jsonify({"jobs": JOBS[:50], "invoices": INVOICES[-20:], "stock": STOCK, "lessons": LESSONS, "customers": CUSTOMERS})

@app.route("/invoice", methods=["POST"])
def create_invoice():
    data = request.get_json() or {}
    customer = data.get("customer", "Customer")
    items_raw = data.get("items", [])
    items = []
    for it in items_raw:
        items.append((it.get("item", ""), int(it.get("qty", 1))))
    inv, err = make_invoice(customer, items)
    if err:
        return jsonify({"error": err})
    return jsonify({"invoice": inv})

@app.route("/stock", methods=["GET", "POST"])
def stock_route():
    if request.method == "POST":
        data = request.get_json() or {}
        item = data.get("item", "")
        qty = int(data.get("qty", 0))
        STOCK[item] = qty
        low = []
        for k, v in STOCK.items():
            if v <= STOCK_LOW_LIMIT:
                low.append(f"{k} = {v} LOW - PHONE BOSS")
        return jsonify({"stock": STOCK, "low_alerts": low})
    return jsonify({"stock": STOCK})

@app.route("/lesson", methods=["POST"])
def add_lesson():
    data = request.get_json() or {}
    save_lesson(data.get("lesson", ""))
    return jsonify({"lessons": LESSONS})

@app.route("/webhook", methods=["GET", "POST"])
def whatsapp_webhook():
    # WhatsApp verification - Meta calls this once
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        if mode == "subscribe" and token == WHATSAPP_VERIFY_TOKEN:
            return challenge, 200
        return "Verification failed", 403
    # Real WhatsApp message comes here
    try:
        data = request.get_json() or {}
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                val = change.get("value", {})
                for m in val.get("messages", []):
                    from_num = m.get("from", "")
                    msg_type = m.get("type", "")
                    text = ""
                    if msg_type == "text":
                        text = m.get("text", {}).get("body", "")
                    elif msg_type == "audio":
                        text = "[Voice Note received - customer sent voice note]"
                    elif msg_type == "image":
                        text = "[Photo received - customer sent photo]"
                    else:
                        text = f"[{msg_type} received]"
                    result = handle_customer(from_num, from_num, text, "WhatsApp")
                    send_whatsapp(from_num, result["reply"][:4000])
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
