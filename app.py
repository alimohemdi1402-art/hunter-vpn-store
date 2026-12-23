import os
import re
import sqlite3
import secrets
import json
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

KEY_FILE = os.path.join(os.path.dirname(__file__), ".secret_key")
if os.getenv("SECRET_KEY"):
    app.secret_key = os.environ["SECRET_KEY"]
else:
    if not os.path.exists(KEY_FILE):
        with open(KEY_FILE, "w") as f:
            f.write(secrets.token_hex(32))
    with open(KEY_FILE) as f:
        app.secret_key = f.read().strip()

app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
DB = os.path.join(os.path.dirname(__file__), "hunter.db")
BOT_URL = "https://t.me/Artin_Dreams_vpnbot"
STORE_DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "store_data.json"))

def load_store_data():
    """Read the bot's existing JSON store without modifying it."""
    try:
        with open(STORE_DATA, "r", encoding="utf-8") as f:
            value = json.load(f)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def connect_db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect_db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)



    with connect_db() as con:
        cols = [r["name"] for r in con.execute("PRAGMA table_info(users)").fetchall()]
        if "telegram_id" not in cols:
            con.execute("ALTER TABLE users ADD COLUMN telegram_id INTEGER")
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id)")
        con.execute("""CREATE TABLE IF NOT EXISTS link_codes (
            code TEXT PRIMARY KEY,
            telegram_id INTEGER NOT NULL,
            expires_at REAL NOT NULL,
            used INTEGER DEFAULT 0
        )""")



def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(24)
    return session["csrf"]


def check_csrf():
    if request.form.get("csrf") != session.get("csrf"):
        abort(400)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper



@app.route("/link", methods=["GET", "POST"])
@login_required
def link_telegram():
    message = ""
    if request.method == "POST":
        check_csrf()
        code = request.form.get("code", "").strip().upper()
        with connect_db() as con:
            row = con.execute(
                "SELECT * FROM link_codes WHERE code=? AND used=0",
                (code,)
            ).fetchone()
            if not row or row["expires_at"] < __import__("time").time():
                message = "کد نامعتبر یا منقضی شده است."
            else:
                try:
                    con.execute(
                        "UPDATE users SET telegram_id=? WHERE id=?",
                        (row["telegram_id"], session["user_id"])
                    )
                    con.execute(
                        "UPDATE link_codes SET used=1 WHERE code=?",
                        (code,)
                    )
                    message = "حساب تلگرام با موفقیت متصل شد."
                except sqlite3.IntegrityError:
                    message = "این حساب تلگرام قبلاً به حساب دیگری متصل شده است."
    return render_template_string("""
    <!doctype html><html lang="fa" dir="rtl">
    <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    """ + STYLE + """
    <header><div class="logo">⚡ HUNTER</div><a href="/account">حساب کاربری</a></header>
    <div class="panel"><h2>اتصال حساب تلگرام</h2>
    <p>{{ message }}</p>
    <p>در ربات دستور /link را بفرست و کد دریافتی را اینجا وارد کن.</p>
    <form method="post">
    <input type="hidden" name="csrf" value="{{ token }}">
    <input name="code" maxlength="8" placeholder="کد یک‌بارمصرف" required>
    <button type="submit">اتصال حساب</button>
    </form></div></body></html>
    """, message=message, token=csrf_token())




STYLE = """
<style>
*{box-sizing:border-box}
body{margin:0;background:#080d19;color:white;font-family:tahoma,Arial}
header{padding:20px 7%;display:flex;justify-content:space-between;
align-items:center;background:#101a2c;flex-wrap:wrap;gap:15px}
.logo{font-size:24px;font-weight:bold;color:#39aaff}
nav a{color:white;text-decoration:none;margin:7px}
.hero{text-align:center;padding:65px 15px 45px}
.hero h1{font-size:35px;color:#39aaff}
.hero p,.card p{color:#aab8ce;line-height:2}
.btn,.buy,button{display:inline-block;background:#087fe5;color:white;
padding:13px 22px;border:0;border-radius:9px;text-decoration:none;
margin-top:12px;font-weight:bold;cursor:pointer}
.btn:hover,.buy:hover,button:hover{background:#159aff}
.section{padding:30px 7%}
.section h2{color:#39aaff}
.products{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:20px}
.card,.panel{background:#121e32;padding:24px;border:1px solid #263a57;
border-radius:16px;text-align:center;max-width:480px;margin:25px auto}
.card h3{color:#39aaff}
input{display:block;width:100%;padding:13px;margin:12px 0;
border:1px solid #344b69;border-radius:8px;background:#0b1424;color:white}
form{text-align:right}
.error{color:#ff7777}
.success{color:#63e6a5}
footer{text-align:center;padding:30px;color:#8796ad}
</style>
"""


@app.route("/")
def home():
    store = load_store_data()
    products = store.get("products", {})
    return render_template_string("""
    <!DOCTYPE html><html lang="fa" dir="rtl"><head>
    <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>HUNTER | VPN STORE</title>""" + STYLE + """
    </head><body>
    <header><div class="logo">⚡ HUNTER</div><nav>
    <a href="/">خانه</a><a href="#products">محصولات</a><a href="#support">پشتیبانی</a>
    {% if session.get('user_id') %}
      <a href="/account">حساب کاربری</a>
    {% else %}
      <a href="/login">ورود</a><a href="/register">ثبت‌نام</a>
    {% endif %}
    </nav></header>
    <section class="hero"><h1>HUNTER VPN STORE</h1>
    <h2>اتصالی سریع و پایدار</h2><p>فروش انواع کانفیگ VPN و سرویس WireGuard</p>
    <a class="btn" href="#products">مشاهده محصولات</a></section>
    <section class="section" id="products"><h2>🛒 محصولات فروشگاه</h2>
    <div class="products">
    {% for name, product in products.items() %}
      <div class="card"><h3>{{ name }}</h3>
      <p>{{ product.get('description', 'سرویس VPN') }}</p>
      {% if product.get('levels') %}
        {% for level, price in product.get('levels', {}).items() %}
          <p>{{ level }} — {{ "{:,}".format(price|int) }} تومان</p>
        {% endfor %}
      {% elif product.get('price_per_gb') %}
        <p>هر گیگابایت: {{ "{:,}".format(product.get('price_per_gb')|int) }} تومان</p>
      {% endif %}
      <a class="buy" href="{{ bot }}">🛒 سفارش در ربات</a></div>
    {% else %}
      <div class="card"><p>محصولی ثبت نشده است. برای سفارش وارد ربات شوید.</p><a class="buy" href="{{ bot }}">ورود به ربات</a></div>
    {% endfor %}
    </div></section>
    <section class="section" id="support"><h2>🎧 پشتیبانی</h2>
    <p>برای راهنمایی و ثبت سفارش به ربات تلگرام مراجعه کنید.</p>
    <a class="btn" href="{{ bot }}">ورود به ربات</a></section>
    <footer>© HUNTER VPN STORE</footer></body></html>
    """, bot=BOT_URL, products=products)


@app.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
            error = "نام کاربری باید ۳ تا ۳۰ کاراکتر و فقط شامل حروف انگلیسی، عدد یا _ باشد."
        elif len(password) < 8:
            error = "رمز عبور باید حداقل ۸ کاراکتر باشد."
        else:
            try:
                with connect_db() as con:
                    cur = con.execute(
                        "INSERT INTO users(username,password_hash) VALUES(?,?)",
                        (username, generate_password_hash(password))
                    )
                    user_id = cur.lastrowid
                session.clear()
                session["user_id"] = user_id
                session["username"] = username
                return redirect(url_for("account"))
            except sqlite3.IntegrityError:
                error = "این نام کاربری قبلاً ثبت شده است."

    return render_template_string("""
    <!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ثبت‌نام HUNTER</title>""" + STYLE + """</head><body>
    <header><div class="logo">⚡ HUNTER</div><nav><a href="/">خانه</a><a href="/login">ورود</a></nav></header>
    <div class="panel"><h2>ثبت‌نام</h2><p class="error">{{ error }}</p>
    <form method="post"><input type="hidden" name="csrf" value="{{ token }}">
    <label>نام کاربری</label><input name="username" minlength="3" maxlength="30" required>
    <label>رمز عبور (حداقل ۸ کاراکتر)</label><input type="password" name="password" minlength="8" required>
    <button type="submit">ساخت حساب</button></form>
    <p>قبلاً ثبت‌نام کردی؟ <a href="/login">وارد شو</a></p></div></body></html>
    """, error=error, token=csrf_token())


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with connect_db() as con:
            user = con.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("account"))
        error = "نام کاربری یا رمز عبور اشتباه است."

    return render_template_string("""
    <!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ورود HUNTER</title>""" + STYLE + """</head><body>
    <header><div class="logo">⚡ HUNTER</div><nav><a href="/">خانه</a><a href="/register">ثبت‌نام</a></nav></header>
    <div class="panel"><h2>ورود به حساب</h2><p class="error">{{ error }}</p>
    <form method="post"><input type="hidden" name="csrf" value="{{ token }}">
    <label>نام کاربری</label><input name="username" required>
    <label>رمز عبور</label><input type="password" name="password" required>
    <button type="submit">ورود</button></form></div></body></html>
    """, error=error, token=csrf_token())


@app.route("/account")
@login_required
def account():
    return render_template_string("""
    <!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>حساب کاربری</title>""" + STYLE + """</head><body>
    <header><div class="logo">⚡ HUNTER</div><nav><a href="/">خانه</a></nav></header>
    <div class="panel"><h2>👤 حساب کاربری</h2>
    <p>خوش آمدی، {{ username }}</p>
    <p>حساب کاربری با موفقیت ساخته شده است.</p>
    <form method="post" action="/logout">
    <input type="hidden" name="csrf" value="{{ token }}">
    <button type="submit">خروج از حساب</button></form></div></body></html>
    """, username=session["username"], token=csrf_token())


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("home"))



@app.route("/admin")
@login_required
def admin_dashboard():
    if session.get("username") != "Amohunter":
        abort(403)
    d = load_store_data()
    users = d.get("users", {})
    balance = sum(int(u.get("balance",0) or 0) for u in users.values() if isinstance(u,dict))
    with connect_db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS site_visits (id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        visits = con.execute("SELECT COUNT(*) FROM site_visits").fetchone()[0]
        regs = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    return render_template_string("""
    <!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    """ + STYLE + """
    <header><div class="logo">⚡ HUNTER ADMIN</div><a href="/account">حساب من</a></header>
    <section class="section"><h2>⚙️ پنل مدیریت</h2><div class="products">
    <div class="card"><h3>بازدید سایت</h3><h2>{{visits}}</h2></div>
    <div class="card"><h3>ثبت‌نام سایت</h3><h2>{{regs}}</h2></div>
    <div class="card"><h3>مشتریان ربات</h3><h2>{{users}}</h2></div>
    <div class="card"><h3>موجودی کیف پول‌ها</h3><h2>{{"{:,}".format(balance)}} تومان</h2></div>
    <div class="card"><h3>محصولات</h3><h2>{{products}}</h2></div>
    <div class="card"><h3>سفارش‌های در انتظار</h3><h2>{{pending}}</h2></div>
    <div class="card"><h3>سفارش‌های تکمیل‌شده</h3><h2>{{completed}}</h2></div>
    <div class="card"><h3>تراکنش‌ها</h3><h2>{{transactions}}</h2></div>
    </div><p>حجم و تاریخ انقضای واقعی پس از اتصال پنل VPN نمایش داده می‌شود.</p>
    </section></html>
    """, visits=visits, regs=regs, users=len(users),
    balance=balance, products=len(d.get("products",{})),
    pending=len(d.get("pending",{})),
    completed=len(d.get("completed_orders",[])),
    transactions=len(d.get("balance_transactions",[])))

# Initialize the database when the app starts under Gunicorn on Render.
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
