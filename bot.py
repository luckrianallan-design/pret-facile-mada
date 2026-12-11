
import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID")

BASE_URL = f"https://api.telegram.org/bot{TOKEN}"

# Temporary application sessions
sessions = {}


def send_message(chat_id, text):
    requests.post(
        f"{BASE_URL}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=15
    )


def handle_message(message):
    chat_id = message["chat"]["id"]
    text = message.get("text", "").strip()

    if text == "/start":
        send_message(
            chat_id,
            "Welcome to Pret Facile Mada!\n\n"
            "We provide loan simulation and application services "
            "in Malagasy Ariary (MGA).\n\n"
            "Commands:\n"
            "/loan - Apply for a loan\n"
            "/help - Get assistance\n"
            "/status - Check application information"
        )

    elif text == "/help":
        send_message(
            chat_id,
            "Pret Facile Mada customer support.\n"
            "Use /loan to begin a loan application."
        )

    elif text == "/status":
        send_message(
            chat_id,
            "Application tracking is being prepared. "
            "Please contact customer support for updates."
        )

    elif text == "/loan":
        sessions[chat_id] = {"step": "amount"}
        send_message(
            chat_id,
            "How much would you like to borrow?\n"
            "Minimum: 100,000 Ar\n"
            "Maximum: 5,000,000 Ar"
        )

    elif chat_id in sessions:
        session = sessions[chat_id]

        if session["step"] == "amount":
            try:
                amount = int(text.replace(" ", "").replace(",", ""))
                if not 100000 <= amount <= 5000000:
                    raise ValueError()

                session["amount"] = amount
                session["step"] = "months"

                send_message(
                    chat_id,
                    "How many months would you like to repay?\n"
                    "Choose between 1 and 24 months."
                )
            except ValueError:
                send_message(chat_id, "Enter a valid amount between 100,000 and 5,000,000 Ar.")

        elif session["step"] == "months":
            try:
                months = int(text)
                if not 1 <= months <= 24:
                    raise ValueError()

                amount = session["amount"]
                rate = 0.02
                monthly_rate = rate
                payment = amount * monthly_rate / (
                    1 - (1 + monthly_rate) ** (-months)
                )

                summary = (
                    "Loan application request\n"
                    f"Amount: {amount:,} Ar\n"
                    f"Period: {months} months\n"
                    f"Estimated monthly payment: {payment:,.0f} Ar\n\n"
                    "This is an estimate, not a loan approval."
                )

                send_message(chat_id, summary)

                if ADMIN_CHAT_ID:
                    send_message(
                        ADMIN_CHAT_ID,
                        summary + f"\nCustomer Telegram ID: {chat_id}"
                    )

                send_message(
                    chat_id,
                    "Your request has been recorded for this session. "
                    "A final application system is still being prepared."
                )

                del sessions[chat_id]

            except ValueError:
                send_message(chat_id, "Please enter a whole number between 1 and 24.")


@app.route("/", methods=["GET"])
def home():
    return "Pret Facile Mada bot is running!"


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True) or {}
    message = data.get("message")

    if message:
        handle_message(message)

    return jsonify({"ok": True})


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing")

    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
