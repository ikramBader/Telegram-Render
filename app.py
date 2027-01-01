import os
import random
import re

import requests
from flask import Flask, jsonify, render_template, render_template_string, request

app = Flask(__name__)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")  # السر يُقرأ من البيئة ولا يُكتب في الكود
TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"

# بيانات تجريبية
ORDERS = {1001: ("قيد التجهيز", "being prepared"),
          1002: ("خرج للتوصيل", "out for delivery"),
          1003: ("تم التسليم", "delivered")}


def normalize(text):
    return re.sub("[أإآ]", "ا", text.lower()).replace("ة", "ه").replace("ى", "ي")


def respond(message):
    text = normalize(message)
    ar = bool(re.search("[\u0600-\u06ff]", text))

    def say(arabic, english):
        return arabic if ar else english

    def has(*words):
        return any(w in text for w in words)

    number = re.search(r"\d+", text)
    if re.match(r"\s*(شكوي|complaint)\s*:\s*\S", text):
        ref = random.randint(10000, 99999)
        return say(f"تم استلام شكواك. رقم المتابعة {ref}.", f"Complaint received. Reference {ref}.")
    if has("شكوي", "مشكله", "اشتكي", "complain", "problem"):
        return say("نأسف لذلك. اكتب: شكوى: ثم تفاصيل المشكلة.",
                   "Sorry about that. Type: complaint: followed by the details.")
    if number:
        order = ORDERS.get(int(number.group()))
        if order:
            return say(f"الطلب {int(number.group())}: {order[0]}.", f"Order {int(number.group())}: {order[1]}.")
        return say("لم أجد طلبًا بهذا الرقم.", "I couldn't find that order number.")
    if has("طلب", "order"):
        return say("أرسل رقم الطلب، مثل 1001.", "Please send your order number, e.g. 1001.")
    if has("ساعات", "دوام", "متي", "فاتحين", "hours", "open"):
        return say("الدوام من السبت إلى الخميس، 9 صباحًا حتى 5 مساءً.",
                   "Open Saturday to Thursday, 9 AM to 5 PM.")
    if has("شكرا", "يسلمو", "thank"):
        return say("على الرحب والسعة.", "You're welcome.")
    if has("مرحبا", "السلام", "اهلا", "/start") or re.search(r"\b(hi|hello|hey)\b", text):
        return say("أهلًا بك. أساعدك في حالة الطلب، الشكاوى، وساعات الدوام.",
                   "Hello! I can help with order status, complaints and business hours.")
    return say("لم أفهم. اسأل عن طلبك أو الدوام أو قدّم شكوى.",
               "I'm not sure I understand. Ask about an order, hours or a complaint.")


def extract_message(update):
    message = update["message"]
    return message["chat"]["id"], message.get("text", "")


def send_telegram_reply(token, chat_id, text):
    url = TELEGRAM_API_URL.format(token=token)
    return requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=10)


@app.route("/webhook", methods=["POST"])
def telegram_webhook():
    update = request.get_json(silent=True) or {}
    if "message" in update:
        chat_id, text = extract_message(update)
        send_telegram_reply(BOT_TOKEN, chat_id, respond(text))
    return jsonify({"ok": True})


@app.route("/chat", methods=["POST"])
def web_chat():
    data = request.get_json(silent=True) or {}
    return jsonify({"reply": respond(str(data.get("text", "")))})


@app.route("/status")
def status_page():
    page = "<!doctype html><title>Bot Status</title><p>Bot: {{ reply }}</p>"
    return render_template_string(page, reply=respond("hi there"))


@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)), debug=True)
