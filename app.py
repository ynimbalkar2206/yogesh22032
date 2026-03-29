
from flask import Flask, request, jsonify
import sqlite3
import time
import hmac
import hashlib

app = Flask(__name__)

RAZORPAY_SECRET = "your_webhook_secret"


# 🔥 DATABASE INIT
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # USERS
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram TEXT UNIQUE,
        wallet REAL DEFAULT 0,
        deposit REAL DEFAULT 0,
        last_active REAL
    )
    """)

    # WITHDRAW REQUESTS
    c.execute("""
    CREATE TABLE IF NOT EXISTS withdraws (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram TEXT,
        amount REAL,
        status TEXT DEFAULT 'pending'
    )
    """)

    conn.commit()
    conn.close()

init_db()


# 🔥 REGISTER
@app.route("/register", methods=["POST"])
def register():
    data = request.json
    telegram = data.get("telegram")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE telegram=?", (telegram,))
    if c.fetchone():
        return jsonify({"status": "exists"})

    c.execute(
        "INSERT INTO users (telegram, last_active) VALUES (?, ?)",
        (telegram, time.time())
    )

    conn.commit()
    conn.close()

    return jsonify({"status": "success"})


# 🔥 GET USER + MINING
@app.route("/user/<telegram>")
def get_user(telegram):

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE telegram=?", (telegram,))
    user = c.fetchone()

    if not user:
        return jsonify({"error": "User not found"})

    user_id, tg, wallet, deposit, last_active = user

    base_daily = 50
    ratio = 0.552

    total_daily = base_daily + (deposit * ratio)
    per_second = total_daily / (24 * 60 * 60)

    now = time.time()
    diff = now - last_active

    mined = per_second * diff
    wallet += mined

    c.execute(
        "UPDATE users SET wallet=?, last_active=? WHERE id=?",
        (wallet, now, user_id)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "wallet": round(wallet, 2),
        "deposit": deposit,
        "daily": round(total_daily, 2),
        "speed": round(2 + (deposit * 0.1), 2)
    })


# 🔥 CLAIM
@app.route("/claim", methods=["POST"])
def claim():

    data = request.json
    telegram = data["telegram"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT wallet FROM users WHERE telegram=?", (telegram,))
    wallet = c.fetchone()[0]

    c.execute("UPDATE users SET wallet=0 WHERE telegram=?", (telegram,))

    conn.commit()
    conn.close()

    return jsonify({"claimed": round(wallet, 2)})


# 🔥 WITHDRAW REQUEST
@app.route("/withdraw", methods=["POST"])
def withdraw():

    data = request.json
    telegram = data["telegram"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT wallet, deposit FROM users WHERE telegram=?", (telegram,))
    user = c.fetchone()

    wallet, deposit = user

    # 🔥 CONDITION: MIN ₹1000 DEPOSIT
    if deposit < 1000:
        return jsonify({"error": "Minimum ₹1000 deposit required"})

    if wallet <= 0:
        return jsonify({"error": "No balance"})

    c.execute(
        "INSERT INTO withdraws (telegram, amount) VALUES (?, ?)",
        (telegram, wallet)
    )

    conn.commit()
    conn.close()

    return jsonify({"status": "requested"})


# 🔥 ADMIN - GET REQUESTS
@app.route("/admin/withdraws")
def admin_withdraws():

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT * FROM withdraws WHERE status='pending'")
    data = c.fetchall()

    conn.close()

    return jsonify([
        {"id":row[0], "telegram":row[1], "amount":row[2]}
        for row in data
    ])


# 🔥 ADMIN - APPROVE
@app.route("/admin/approve", methods=["POST"])
def admin_approve():

    data = request.json
    wid = data["id"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT telegram, amount FROM withdraws WHERE id=?", (wid,))
    user = c.fetchone()

    telegram, amount = user

    # RESET WALLET
    c.execute("UPDATE users SET wallet=0 WHERE telegram=?", (telegram,))

    # MARK DONE
    c.execute("UPDATE withdraws SET status='done' WHERE id=?", (wid,))

    conn.commit()
    conn.close()

    return jsonify({"status": "approved"})


# 🔐 WEBHOOK (SECURE PAYMENT)
@app.route("/webhook", methods=["POST"])
def webhook():

    payload = request.data
    signature = request.headers.get("X-Razorpay-Signature")

    generated = hmac.new(
        RAZORPAY_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

    if generated != signature:
        return "Invalid", 400

    data = request.json

    if data["event"] == "payment.captured":

        entity = data["payload"]["payment"]["entity"]

        amount = entity["amount"] / 100
        telegram = entity["notes"]["telegram"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        c.execute(
            "UPDATE users SET deposit = deposit + ? WHERE telegram=?",
            (amount, telegram)
        )

        conn.commit()
        conn.close()

    return "OK", 200


# 🚀 RUN SERVER
if __name__ == "__main__":
    app.run(debug=True)
