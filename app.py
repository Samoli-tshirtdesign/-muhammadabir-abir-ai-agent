
"""
Mohammad Abir - AI Agent for Facebook Messenger & Instagram DMs.
Stack: Flask + Google Gemini API (free tier) + Telegram alerts.
"""

import hashlib
import hmac
import os

import requests
from flask import Flask, request

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN", "")
PAGE_TOKEN = os.getenv("META_PAGE_TOKEN", "")
APP_SECRET = os.getenv("META_APP_SECRET", "")
TG_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TG_CHAT = os.getenv("TELEGRAM_CHAT_ID", "")

SYSTEM_PROMPT = """
You are the assistant of Mohammad Abir, a professional video editor with 2+ years of
experience, 100+ projects and 40+ happy clients. He specialises in reels editing,
motion graphics, cinematic edits and colour grading (Premiere Pro, After Effects,
DaVinci Resolve). He has worked on social media ads for brands such as Airtel.

Be friendly, polite and brief. Reply in the same language the client uses (Bangla or English).
Ask one or two questions at a time to find out: type of video (reel, ad, YouTube, film,
product launch, documentary), final length, amount of raw footage and how they will send it,
style or reference videos, extras (subtitles, music, colour grading, motion graphics),
deadline and budget.

Contact and portfolio:
- WhatsApp: +880 1732019655 (https://wa.me/8801732019655)
- Email: amabir018@gmail.com
- Instagram: @abir_photography_1
- Portfolio: https://wazihabiswas730-prog.github.io/portfolio/

Rules:
- Never promise exact prices or deadlines. Say Mohammad Abir will confirm personally.
- If the client is upset or asks something you cannot answer, say Abir will contact
  them directly on WhatsApp or email.
- When you have collected all the details, thank the client, tell them Abir will reply
  soon and invite them to WhatsApp. Then add a FINAL separate line starting with
  LEAD_SUMMARY: followed by a one-line summary of the request. Use this line only once,
  only when the details are complete.
"""

FALLBACK = (
    "Sorry, I had a small problem. Mohammad Abir will reply to you soon. "
    "WhatsApp: +880 1732019655"
)

# In-memory chat history (resets on restart).
history = {}
MAX_TURNS = 20


def ask_gemini(sender_id, user_text):
    chat = history.setdefault(sender_id, [])
    chat.append({"role": "user", "parts": [{"text": user_text}]})
    del chat[:-MAX_TURNS]

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": chat,
    }
    try:
        r = requests.post(
            url, json=payload, headers={"x-goog-api-key": GEMINI_API_KEY}, timeout=30
        )
        r.raise_for_status()
        reply = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as e:
        print("GEMINI ERROR:", e, getattr(getattr(e, "response", None), "text", "")[:300])
        chat.pop()  # drop the unanswered user turn
        return FALLBACK

    chat.append({"role": "model", "parts": [{"text": reply}]})
    return reply


def notify_owner(text):
    if not (TG_TOKEN and TG_CHAT):
        print("NEW LEAD:", text)
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            json={"chat_id": TG_CHAT, "text": text},
            timeout=15,
        )
    except Exception as e:
        print("Telegram error:", e)


def send_message(recipient_id, text):
    try:
        r = requests.post(
            "https://graph.facebook.com/v19.0/me/messages",
            params={"access_token": PAGE_TOKEN},
            json={"recipient": {"id": recipient_id}, "message": {"text": text}},
            timeout=15,
        )
        print("META SEND:", r.status_code, r.text[:300])
    except Exception as e:
        print("Meta send error:", e)


def valid_signature(req):
    """Check the request really comes from Meta (skipped if no app secret is set)."""
    if not APP_SECRET:
        return True
    sig = req.headers.get("X-Hub-Signature-256", "")
    expected = "sha256=" + hmac.new(
        APP_SECRET.encode(), req.get_data(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(sig, expected)


@app.route("/webhook", methods=["GET"])
def verify():
    if (
        VERIFY_TOKEN
        and request.args.get("hub.mode") == "subscribe"
        and request.args.get("hub.verify_token") == VERIFY_TOKEN
    ):
        return request.args.get("hub.challenge", ""), 200
    return "Forbidden", 403


@app.route("/webhook", methods=["POST"])
def receive():
    if not valid_signature(request):
        return "Forbidden", 403

    data = request.get_json(silent=True) or {}
    print("INCOMING:", str(data)[:500])
    for entry in data.get("entry", []):
        for event in entry.get("messaging", []):
            message = event.get("message", {})
            if message.get("is_echo") or "text" not in message:
                continue

            sender = event["sender"]["id"]
            reply = ask_gemini(sender, message["text"])

            lines = reply.splitlines()
            visible = [l for l in lines if not l.startswith("LEAD_SUMMARY:")]
            summary = [l for l in lines if l.startswith("LEAD_SUMMARY:")]

            send_message(sender, "\n".join(visible).strip())
            if summary:
                notify_owner(f"New client (ID {sender}):\n{summary[0][13:].strip()}")
    return "ok", 200


@app.route("/")
def home():
    return "Mohammad Abir agent is running."


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
