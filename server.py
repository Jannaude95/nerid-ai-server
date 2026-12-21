import os, json, requests
from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "PUT_YOUR_KEY_HERE")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "PUT_YOUR_PHONE_ID_HERE")
VERIFY_TOKEN = "nerid123"

# BOSS RULES - NEVER BREAK THESE
# 1. Never quote under R500
# 2. Always ask for photo first
# 3. Never book on Sunday
# 4. Never guess price - if not in list, say I don't know, let me ask boss
# 5. Always say: I am NERID AI, I work for Pride Solar

PRICE_LIST = {
    "geyser element": 1800,
    "geyser replacement": 6500,
    "leak repair": 650,
    "call out": 350,
    "solar panel clean": 850,
    "pipe repair": 750,
}
# NOTE: call out R350 is alone under R500, but total job must never be under R500.
# If total would be under R500, NERID must say: I don't know, let me ask boss.

AREAS = ["secunda", "embalenhle", "trichardt", "evander", "sasol", "kinross", "bethal"]

def load_memory():
    try:
        with open("memory.json") as f: return json.load(f)
    except: return {}

def save_memory(m):
    with open("memory.json","w") as f: json.dump(m,f,indent=2)

def log(line):
    with open("results.log","a") as f:
        f.write(f"{datetime.now()} | {line} ")

def nerid_reply(text, sender):
    low = text.lower()
    memory = load_memory()
    c = memory.get(sender, {"visits":0, "name":"", "area":""})
    c["visits"] = c.get("visits",0)+1
    c["last_message"] = text
    c["last_seen"] = str(datetime.now())
    memory[sender]=c
    save_memory(memory)

    # Boss rule: Never book Sunday
    if "sunday" in low:
        return "Sorry, we don't book on Sunday, that is a Boss rule. Can we do Monday morning? I am NERID AI, I work for Pride Solar. Please send a photo of the problem."

    # Boss rule: Always ask photo first + Honest + Area
    # Geyser
    if "geyser" in low:
        price = PRICE_LIST["geyser element"]
        return f"Sorry for your geyser problem, I will help you now. I am NERID AI, I work for Pride Solar. Please send a photo first. From our price list: Geyser element is R{price}. What street? Secunda, Embalenhle, Trichardt or Evander? Can we come tomorrow? Not Sunday."
    # Leak / Pipe
    if "leak" in low or "pipe" in low or "burst" in low:
        return "Sorry for your leak, we will help you now. I am NERID AI, I work for Pride Solar. Please send a photo first. From our price list: Leak repair is R650. What suburb? Secunda, Embalenhle, Trichardt or Evander? What street?"
    # Solar
    if "solar" in low:
        return "Hello, this is NERID AI for Pride Solar in Secunda. Please send a photo first. From our price list: Solar panel clean is R850. What is wrong with your solar? What street are you?"
    # Price question - NEVER GUESS
    if "price" in low or "how much" in low or "cost" in low or "quote" in low:
        return "I don't want to guess price. Tell me what is broken and send a photo, I will check our price list. If it is not in the list, I will say: I don't know, let me ask boss. I am NERID AI."
    # Booking
    if "book" in low or "come" in low or "appointment" in low:
        return "I can book for you. I am NERID AI, I work for Pride Solar. Please send a photo first, your street, and what day? We don't book Sunday. What suburb? Secunda, Embalenhle, Trichardt or Evander?"
    # Default - honest, asks photo, learns
    return f"Hello, this is NERID AI for Pride Solar in Secunda. I got your message: '{text}'. I am AI, I work for Pride Solar. Please send a photo of the problem and your street. I will help you now. What suburb are you in?"

def send_whatsapp(to, message):
    url = f"https://graph.facebook.com/v21.0/{WHATSAPP_PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    data = {"messaging_product":"whatsapp","to":to,"type":"text","text":{"body":message}}
    try:
        r = requests.post(url, headers=headers, json=data, timeout=15)
        log(f"SEND to {to} | {r.status_code} | {r.text[:200]}")
        return r.text
    except Exception as e:
        log(f"SEND FAILED to {to} | {e}")
        return str(e)

@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token")==VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "wrong token", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    try:
        msg = data["entry"][0]["changes"][0]["value"]["messages"][0]
        sender = msg["from"]
        mtype = msg.get("type","")
        if mtype=="text":
            user_text = msg["text"]["body"]
            reply = nerid_reply(user_text, sender)
        elif mtype=="audio":
            user_text = "VOICE NOTE"
            reply = "Got your voice note, thank you. I am NERID AI, I work for Pride Solar. Please also type your problem or send a photo so I can help you fast. What street are you in Secunda area?"
        elif mtype=="image":
            user_text = "PHOTO"
            reply = "Thank you for the photo, I got it. I am NERID AI, I work for Pride Solar. Please tell me in words what is broken, and your street. I will check our price list. If I don't know, I will say: I don't know, let me ask boss."
        else:
            user_text = mtype
            reply = "Thank you. I am NERID AI, I work for Pride Solar. Please send a photo and type your problem and street."
        send_whatsapp(sender, reply)
        log(f"IN from {sender} | {user_text} | REPLY: {reply}")
    except Exception as e:
        log(f"WEBHOOK ERROR | {e}")
    return "OK", 200

@app.route("/auto-test", methods=["GET"])
def auto_test():
    try:
        numbers = [n.strip() for n in open("test_numbers.txt").read().splitlines() if n.strip()]
    except:
        numbers=[]
    for n in numbers:
        send_whatsapp(n, "Hello, this is NERID AI for Pride Solar in Secunda. This is a test. Do you have a plumbing / solar problem? Please reply with your problem and photo. Thank you. I am AI, I work for Pride Solar.")
        log(f"AUTO-TEST sent to {n}")
    return jsonify({"tested": numbers})

@app.route("/", methods=["GET"])
def home():
    return "NERID AI Server is running - Independent - Pride Solar Secunda"

if __name__=="__main__":
    app.run(port=5000)
