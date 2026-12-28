import os
import re
import json
import time
import secrets
import sqlite3
from pathlib import Path
from functools import wraps
from datetime import datetime
from flask import (
    Flask, render_template_string, request, redirect, url_for,
    session, abort, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
DB = BASE_DIR / "hunter.db"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
STORE_DATA = Path(os.getenv("HUNTER_STORE_DATA", str(BASE_DIR.parent / "store_data.json")))
BOT_URL_DEFAULT = os.getenv("BOT_URL", "https://" + "t.me/" + "Artin_Dreams_vpnbot")
SUPPORT_DEFAULT = os.getenv("SUPPORT_HANDLE", "@hun_ter48")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)

app = Flask(__name__)
KEY_FILE = BASE_DIR / ".secret_key"
if os.getenv("SECRET_KEY"):
    app.secret_key = os.environ["SECRET_KEY"]
elif KEY_FILE.exists():
    app.secret_key = KEY_FILE.read_text(encoding="utf-8").strip()
else:
    app.secret_key = secrets.token_hex(32)
    KEY_FILE.write_text(app.secret_key, encoding="utf-8")
    try:
        KEY_FILE.chmod(0o600)
    except OSError:
        pass

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=3 * 1024 * 1024,
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 14,
)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

STYLE = r"""
<style>
:root{--bg:#080d18;--panel:#111c2e;--panel2:#16243a;--line:#263a56;--blue:#2498ff;--cyan:#4bd4ff;--muted:#9aabc2;--green:#49d69a;--red:#ff6f7d}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 80% -10%,#142e4d 0,transparent 38%),var(--bg);color:#f4f8ff;font-family:tahoma,Arial,sans-serif;line-height:1.9}
a{color:var(--cyan);text-decoration:none}a:hover{color:white}header{position:sticky;top:0;z-index:5;background:#0b1424ed;backdrop-filter:blur(12px);border-bottom:1px solid var(--line);padding:13px max(5%,calc((100% - 1120px)/2));display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;font-weight:900;font-size:21px;color:white}.brand img{width:{{ site_logo_size }}px;height:{{ site_logo_size }}px;object-fit:contain;border-radius:10px}.brand-mark{width:{{ site_logo_size }}px;height:{{ site_logo_size }}px;border-radius:12px;background:linear-gradient(145deg,#1479d5,#43d5ff);display:grid;place-items:center;font-size:30px;color:#061222}
nav{display:flex;gap:16px;align-items:center;flex-wrap:wrap;font-size:13px}nav a{color:#d7e6fa}
.wrap{width:min(1120px,92%);margin:auto}.hero{padding:68px 0 48px;text-align:center}.eyebrow{color:var(--cyan);font-weight:bold;letter-spacing:1px}.hero h1{font-size:clamp(32px,6vw,56px);line-height:1.35;margin:8px 0;color:white}.hero h1 span{color:var(--cyan)}.hero p{color:var(--muted);max-width:650px;margin:0 auto 22px}.actions{display:flex;justify-content:center;gap:12px;flex-wrap:wrap}
.btn,button{display:inline-flex;align-items:center;justify-content:center;gap:8px;border:0;border-radius:11px;padding:11px 18px;background:linear-gradient(120deg,#0877db,#21a9ff);color:white;font-weight:bold;font-family:inherit;cursor:pointer}.btn.secondary{background:#1a2a41;border:1px solid var(--line)}button.danger{background:#a52e46}.btn:hover,button:hover{filter:brightness(1.12);color:white}
.section{padding:24px 0 36px}.section-head{display:flex;align-items:end;justify-content:space-between;gap:12px;flex-wrap:wrap}.section h2{font-size:23px;margin:0 0 14px}.muted{color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:15px}.card,.panel{background:linear-gradient(155deg,var(--panel),#0e192a);border:1px solid var(--line);border-radius:17px;padding:20px;box-shadow:0 12px 32px #0002}.card h3{margin:0 0 7px;color:#eaf6ff}.price{color:var(--cyan);font-weight:bold}.tag{display:inline-block;background:#153653;color:#9de2ff;border:1px solid #24557b;border-radius:99px;padding:2px 10px;font-size:12px}
.form-panel{max-width:470px;margin:36px auto}.form-panel h1{margin-top:0}.field{margin:12px 0}.field label{display:block;color:#c7d7ec;font-size:13px}.field input,.field textarea,.field select{width:100%;padding:12px;border:1px solid #334b6c;border-radius:10px;background:#091323;color:white;font:inherit;outline:none}.field input:focus,.field textarea:focus{border-color:var(--blue)}.field textarea{min-height:100px}.notice{padding:11px 14px;border-radius:10px;background:#15334b;border:1px solid #245a7a;margin:12px 0}.error{color:#ff9ba5}.success{color:#7aefb8}
.stat{font-size:25px;font-weight:bold;color:var(--cyan)}.stat-label{color:var(--muted);font-size:13px}.table-wrap{overflow:auto;border:1px solid var(--line);border-radius:13px}table{width:100%;border-collapse:collapse;min-width:520px;background:#0e192a}th,td{padding:11px 13px;text-align:right;border-bottom:1px solid #22344c;font-size:13px}th{background:#15253a;color:#aee5ff}tr:last-child td{border-bottom:0}.empty{padding:20px;text-align:center;color:var(--muted)}
.dashboard{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:13px}.dash-link{display:block;color:white}.dash-link:hover{border-color:var(--blue)}.two-col{display:grid;grid-template-columns:1fr 1fr;gap:15px}@media(max-width:650px){.two-col{grid-template-columns:1fr}.hero{padding-top:45px}nav{gap:10px}}
footer{border-top:1px solid var(--line);margin-top:30px;padding:25px 4%;text-align:center;color:#7589a5;font-size:12px}
.logo-preview{width:86px;height:86px;object-fit:contain;background:#091323;border:1px solid var(--line);border-radius:14px;padding:8px}
.badge-ok{color:#7aefb8}.toolbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.toolbar input{min-width:220px;max-width:100%;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:#091323;color:white;font:inherit}.mini{font-size:12px;color:var(--muted)}.metric-note{font-size:11px;color:var(--muted)}

.hunter-live-bg{position:fixed;inset:0;z-index:0;pointer-events:none;background-size:cover;background-position:center;background-repeat:no-repeat;opacity:.30;overflow:hidden}
body>header,body>main,body>footer{position:relative;z-index:1}
.hunter-live-bg.mode-zoom{animation:hunterZoom 32s ease-in-out infinite alternate}
.hunter-live-bg.mode-particles{animation:hunterGlow 7s ease-in-out infinite alternate}
.hunter-live-bg.mode-soft{animation:hunterZoom 48s ease-in-out infinite alternate}
.hunter-live-bg:after{content:"";position:absolute;inset:0;background-image:radial-gradient(circle at 18% 28%,#65dfff88 0 1px,transparent 3px),radial-gradient(circle at 75% 65%,#2498ff99 0 2px,transparent 4px);background-size:230px 230px;animation:hunterParticles 18s linear infinite}
@keyframes hunterZoom{from{transform:scale(1)}to{transform:scale(1.13)}}
@keyframes hunterGlow{from{filter:brightness(.85)}to{filter:brightness(1.2) saturate(1.35)}}
@keyframes hunterParticles{from{background-position:0 0}to{background-position:230px -230px}}
@media(prefers-reduced-motion:reduce){.hunter-live-bg,.hunter-live-bg:after{animation:none!important}}

</style>
"""

class PGCompat:
    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        self.raw.__enter__()
        return self

    def __exit__(self, *args):
        return self.raw.__exit__(*args)

    def execute(self, sql, params=()):
        return self.raw.execute(sql.replace("?", "%s"), params)


def connect_db():
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        import psycopg
        from psycopg.rows import dict_row
        raw = psycopg.connect(database_url, row_factory=dict_row, connect_timeout=15)
        return PGCompat(raw)
    con = sqlite3.connect(DB, timeout=20)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    if os.getenv("DATABASE_URL", "").strip():
        with connect_db() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS users(
                id BIGSERIAL PRIMARY KEY, username TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                telegram_id BIGINT
            )""")
            con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_lower ON users(LOWER(username))")
            con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id)")
            con.execute("""CREATE TABLE IF NOT EXISTS link_codes(
                code TEXT PRIMARY KEY, telegram_id BIGINT NOT NULL,
                expires_at DOUBLE PRECISION NOT NULL, used INTEGER DEFAULT 0
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS site_visits(
                id BIGSERIAL PRIMARY KEY, path TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS site_messages(
                id BIGSERIAL PRIMARY KEY, user_id BIGINT NOT NULL,
                subject TEXT NOT NULL, body TEXT NOT NULL,
                status TEXT DEFAULT 'جدید',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS site_settings(
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            )""")
            defaults = {
                "bot_url": BOT_URL_DEFAULT, "support_handle": SUPPORT_DEFAULT,
                "site_logo": "", "bot_logo": "", "channel_logo": ""
            }
            for k, v in defaults.items():
                con.execute(
                    "INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO NOTHING",
                    (k, v)
                )
        return

    with connect_db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            telegram_id INTEGER
        )""")
        cols = {r["name"] for r in con.execute("PRAGMA table_info(users)")}
        if "telegram_id" not in cols:
            con.execute("ALTER TABLE users ADD COLUMN telegram_id INTEGER")
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id)")
        con.execute("""CREATE TABLE IF NOT EXISTS link_codes(
            code TEXT PRIMARY KEY, telegram_id INTEGER NOT NULL,
            expires_at REAL NOT NULL, used INTEGER DEFAULT 0
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS site_visits(
            id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS site_messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            subject TEXT NOT NULL, body TEXT NOT NULL,
            status TEXT DEFAULT 'جدید', created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS site_settings(
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        )""")
        defaults = {
            "bot_url": BOT_URL_DEFAULT, "support_handle": SUPPORT_DEFAULT,
            "site_logo": "", "bot_logo": "", "channel_logo": ""
        }
        for k, v in defaults.items():
            con.execute("INSERT OR IGNORE INTO site_settings(key,value) VALUES(?,?)", (k, v))


def get_settings():
    with connect_db() as con:
        return {r["key"]: r["value"] for r in con.execute("SELECT key,value FROM site_settings")}

def set_setting(key, value):
    with connect_db() as con:
        con.execute("INSERT INTO site_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

@app.context_processor
def inject_site_logo_size():
    return {"site_logo_size": get_settings().get("site_logo_size", "80")}

def load_store_data():
    try:
        with STORE_DATA.open("r", encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError, TypeError):
        d = {}

    if not isinstance(d, dict):
        d = {}

    products = d.get("products")
    if not isinstance(products, dict) or not products:
        d["products"] = {
            "✅V2BOX-V2RAY✅": {
                "description": "حجم را بصورت دستی وارد کنید",
                "levels": {},
                "price_per_gb": 5000
            },
            "Wirguard Gaming": {
                "description": ".",
                "levels": {},
                "price_per_gb": 11000
            },
            "Wirguard Gaming Pro": {
                "description": "وایرگارد گیمینگ پرو قوی ترین وایرگارد حال حاضر",
                "levels": {},
                "price_per_gb": 20000
            },
            "Ping best": {
                "description": "با این محصول میتوانید وبگردی کنید و پینگ زیر 60 دریافت کنید",
                "levels": {},
                "price_per_gb": 10000
            }
        }

    return d

def current_user():
    if not session.get("user_id"):
        return None
    with connect_db() as con:
        return con.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()

def is_admin(user=None):
    user = user or current_user()
    if not user:
        return False
    if ADMIN_ID and user["telegram_id"] is not None:
        return int(user["telegram_id"]) == ADMIN_ID
    # Backward compatibility with the existing site's administrator account.
    return user["username"].casefold() == "amohunter"

def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(24)
    return session["csrf"]

def check_csrf():
    if not secrets.compare_digest(request.form.get("csrf", ""), session.get("csrf", "")):
        abort(400)

def safe_auth_destination(user=None):
    target = session.get("auth_next") or request.args.get("next", "")
    if isinstance(target, str) and target.startswith("/") and not target.startswith("//"):
        return target
    user = user or current_user()
    if is_admin(user):
        return url_for("admin_dashboard")
    return url_for("account")


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            session.clear()
            session["auth_next"] = request.path
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if not is_admin():
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def money(value):
    try:
        return f"{int(value or 0):,} تومان"
    except (ValueError, TypeError):
        return "—"

def stamp(value):
    if not value:
        return "ثبت نشده"
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value).strftime("%Y/%m/%d")
        return str(value)
    except Exception:
        return str(value)

def user_bot_records(uid):
    d = load_store_data()
    key = str(uid)
    user = d.get("users", {}).get(key, {}) if isinstance(d.get("users"), dict) else {}
    completed = [x for x in d.get("completed_orders", []) if str(x.get("uid")) == key]
    pending = [x for x in d.get("pending", {}).values() if str(x.get("uid")) == key]
    delivery = [x for x in d.get("awaiting_delivery", {}).values() if str(x.get("uid")) == key]
    tx = [x for x in d.get("balance_transactions", []) if str(x.get("uid")) == key]
    services = []
    for rec in completed:
        order = rec.get("order", {}) or {}
        if order.get("kind", "purchase") not in ("purchase", "trial"):
            continue
        services.append({
            "product": order.get("product", "سرویس"),
            "level": order.get("level", "—"),
            "price": order.get("price", 0),
            "volume": order.get("volume_gb") or order.get("volume_mb") or order.get("volume") or None,
            "remaining": order.get("remaining_gb") or order.get("remaining_mb") or order.get("remaining_volume") or None,
            "expiry": order.get("expires_at") or order.get("expiry") or order.get("valid_until") or order.get("expire_date"),
            "created": rec.get("created_at") or rec.get("date") or rec.get("delivered_at"),
            "status": "تحویل‌شده",
        })
    return d, user, completed, pending, delivery, tx, services

@app.before_request
def track_visit():
    if request.endpoint and request.endpoint != "static":
        try:
            with connect_db() as con:
                con.execute("INSERT INTO site_visits(path) VALUES(?)", (request.path[:250],))
        except Exception:
            pass

@app.context_processor
def common_context():
    return {"settings": get_settings(), "csrf": csrf_token, "site_admin": is_admin()}

@app.route("/")
def home():
    store = load_store_data()
    products = store.get("products", {}) if isinstance(store.get("products"), dict) else {}
    settings = get_settings()
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>HUNTER | VPN STORE</title>{% if settings.site_logo %}<link rel="icon" href="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% endif %}""" + STYLE + """</head><body>{% if settings.get('background_enabled') == '1' and settings.get('background_image') %}<div class="hunter-live-bg mode-{{ settings.get('background_effect','zoom') }}" style="background-image:linear-gradient(120deg,#07101dcc,#07101d99),url('{{ url_for('static',filename='uploads/'+settings.get('background_image')) }}')"></div>{% endif %}
<header><a class="brand" href="/">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER <small>VPN STORE</small></span></a><nav><a href="/">خانه</a><a href="#products">سرویس‌ها</a><a href="#support">پشتیبانی</a>{% if session.get('user_id') %}<a href="/account">حساب من</a>{% else %}<a href="/login">ورود</a><a href="/register">ثبت‌نام</a>{% endif %}</nav></header>
<main class="wrap"><section class="hero"><div class="eyebrow">⚡ اتصال مطمئن، مدیریت آسان</div><h1>HUNTER <span>VPN STORE</span></h1><p>فروش و مدیریت سرویس‌های VPN در یک حساب کاربری. خرید از ربات تلگرام انجام می‌شود و اطلاعات سفارش‌ها در پنل شما نمایش داده خواهد شد.</p><div class="actions"><a class="btn" href="#products">مشاهده سرویس‌ها</a><a class="btn secondary" href="/order">ورود به ربات</a></div></section>
<section class="section" id="products"><div class="section-head"><h2>🛒 سرویس‌های فروشگاه</h2><span class="muted">قیمت‌ها از تنظیمات فروشگاه خوانده می‌شوند</span></div><div class="grid">
{% for name,p in products.items() %}<article class="card"><span class="tag">HUNTER SERVICE</span><h3>{{ name }}</h3><p class="muted">{{ p.get('description','سرویس VPN') }}</p>{% if p.get('levels') %}{% for level,price in p.get('levels',{}).items() %}<div class="price">{{ level }} · {{ "{:,}".format(price|int) }} تومان</div>{% endfor %}{% elif p.get('price_per_gb') %}<div class="price">هر گیگابایت {{ "{:,}".format(p.get('price_per_gb')|int) }} تومان</div>{% endif %}<a class="btn" href="/order">سفارش در ربات</a></article>{% else %}<div class="card">هنوز محصولی در فروشگاه ثبت نشده است.</div>{% endfor %}</div></section>
<section class="section"><div class="section-head"><h2>⚡ چرا HUNTER؟</h2><span class="muted">مدیریت ساده سرویس در یک حساب</span></div><div class="grid"><article class="card"><h3>🔐 حساب اختصاصی</h3><p class="muted">سفارش‌ها و وضعیت حساب را در پنل شخصی پیگیری کن.</p></article><article class="card"><h3>💳 پرداخت آسان</h3><p class="muted">خرید از طریق ربات و انتخاب روش پرداخت در دسترس است.</p></article><article class="card"><h3>📊 پیگیری سفارش</h3><p class="muted">وضعیت سفارش‌ها و سوابق تراکنش‌ها را یک‌جا ببین.</p></article><article class="card"><h3>🎧 پشتیبانی</h3><p class="muted">برای راهنمایی و پیگیری، از راه ارتباطی پشتیبانی استفاده کن.</p></article></div></section><section class="section"><h2>🚀 روش خرید</h2><div class="grid"><article class="card"><span class="tag">مرحله ۱</span><h3>ساخت حساب</h3><p class="muted">در سایت ثبت‌نام کن و حساب تلگرامت را متصل کن.</p></article><article class="card"><span class="tag">مرحله ۲</span><h3>انتخاب سرویس</h3><p class="muted">از فهرست سرویس‌ها، گزینه موردنظرت را در ربات انتخاب کن.</p></article><article class="card"><span class="tag">مرحله ۳</span><h3>پرداخت و پیگیری</h3><p class="muted">پرداخت را انجام بده و وضعیت سفارش را در پنل کاربری ببین.</p></article></div></section><section class="section"><h2>❓ پرسش‌های پرتکرار</h2><div class="grid"><article class="card"><h3>خرید از کجا انجام می‌شود؟</h3><p class="muted">ثبت سفارش و پرداخت فعلاً از طریق ربات تلگرام انجام می‌شود.</p></article><article class="card"><h3>چطور سرویس‌هایم را ببینم؟</h3><p class="muted">پس از اتصال حساب تلگرام، وارد پنل کاربری شو.</p></article><article class="card"><h3>حجم باقی‌مانده چه زمانی نمایش داده می‌شود؟</h3><p class="muted">پس از اتصال پنل VPN و فعال‌شدن API آن، اطلاعات واقعی نمایش داده می‌شود.</p></article></div></section><section class="section" id="support"><div class="card"><h2>🎧 پشتیبانی HUNTER</h2><p class="muted">برای خرید و راهنمایی با پشتیبانی در تلگرام ارتباط بگیرید.</p><a class="btn secondary" href="https://t.me/{{ settings.support_handle|replace('@','') }}">ارتباط با پشتیبانی</a></div></section></main><footer>© HUNTER VPN STORE · تمامی حقوق محفوظ است</footer></body></html>""", products=products)

@app.route("/order")
@login_required
def order():
    settings = get_settings()
    return redirect(settings.get("bot_url") or url_for("account"))


@app.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
            error = "نام کاربری باید ۳ تا ۳۰ کاراکتر و شامل حروف انگلیسی، عدد یا _ باشد."
        elif len(password) < 8:
            error = "رمز عبور باید حداقل ۸ کاراکتر باشد."
        else:
            try:
                with connect_db() as con:
                    cur = con.execute("INSERT INTO users(username,password_hash) VALUES(?,?) RETURNING id",
                                      (username, generate_password_hash(password)))
                    user_id = cur.fetchone()["id"]
                next_url = url_for("admin_dashboard") if username.casefold() == "amohunter" else url_for("account")
                session.clear()
                session.permanent = True
                session["user_id"] = user_id
                return redirect(next_url)
            except Exception as e:
                if e.__class__.__name__ not in ("IntegrityError", "UniqueViolation"):
                    raise
                error = "این نام کاربری قبلاً ثبت شده است."
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER</span></a><nav><a href="/">خانه</a><a href="/login">ورود</a></nav></header><main class="wrap"><section class="panel form-panel"><h1>ساخت حساب کاربری</h1>{% if error %}<p class="error">{{ error }}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{ token }}"><div class="field"><label>نام کاربری</label><input name="username" minlength="3" maxlength="30" autocomplete="username" required></div><div class="field"><label>رمز عبور (حداقل ۸ کاراکتر)</label><input type="password" name="password" minlength="8" autocomplete="new-password" required></div><button>ثبت‌نام</button></form><p class="muted">حساب داری؟ <a href="/login">وارد شو</a></p></section></main></body></html>""", error=error, token=csrf_token())

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with connect_db() as con:
            user = con.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            next_url = safe_auth_destination(user)
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            return redirect(next_url)
        error = "نام کاربری یا رمز عبور اشتباه است."
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER</span></a><nav><a href="/">خانه</a><a href="/register">ثبت‌نام</a></nav></header><main class="wrap"><section class="panel form-panel"><h1>ورود به حساب</h1>{% if error %}<p class="error">{{ error }}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{ token }}"><div class="field"><label>نام کاربری</label><input name="username" autocomplete="username" required></div><div class="field"><label>رمز عبور</label><input type="password" name="password" autocomplete="current-password" required></div><button>ورود</button></form><p class="muted">حساب نداری؟ <a href="/register">ثبت‌نام کن</a></p></section></main></body></html>""", error=error, token=csrf_token())

@app.route("/account")
@login_required
def account():
    u = current_user()
    if u["telegram_id"]:
        d, bot_user, completed, pending, delivery, tx, services = user_bot_records(u["telegram_id"])
        balance = bot_user.get("balance", 0) if isinstance(bot_user, dict) else 0
        telegram_status = f"متصل · {u['telegram_id']}"
        trial = d.get("trial_requests", {}).get(str(u["telegram_id"]), {})
        trial_status = trial.get("status", "درخواستی ثبت نشده")
    else:
        balance, completed, pending, delivery, tx, services = 0, [], [], [], [], []
        telegram_status = "متصل نشده"
        trial_status = "ابتدا تلگرام را متصل کن"
    with connect_db() as con:
        messages = con.execute("SELECT * FROM site_messages WHERE user_id=? ORDER BY id DESC LIMIT 10", (u["id"],)).fetchall()
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>پنل کاربری HUNTER</title>""" + STYLE + """<body><header><a class="brand" href="/">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER</span></a><nav><a href="/">فروشگاه</a><a href="/link">اتصال تلگرام</a>{% if site_admin %}<a href="/admin">مدیریت</a>{% endif %}<form method="post" action="/logout" style="margin:0"><input type="hidden" name="csrf" value="{{ token }}"><button class="secondary">خروج</button></form></nav></header><main class="wrap"><section class="section"><div class="section-head"><h2>👤 سلام {{ username }}</h2><span class="tag">{{ telegram_status }}</span></div><div class="dashboard"><div class="card"><div class="stat">{{ balance_text }}</div><div class="stat-label">موجودی کیف پول ربات</div></div><div class="card"><div class="stat">{{ services|length }}</div><div class="stat-label">سرویس‌های تحویل‌شده</div></div><div class="card"><div class="stat">{{ pending|length + delivery|length }}</div><div class="stat-label">سفارش‌های در جریان</div></div><div class="card"><div class="stat">{{ tx|length }}</div><div class="stat-label">تراکنش‌ها</div></div><div class="card"><div class="stat" style="font-size:17px">{{ trial_status }}</div><div class="stat-label">وضعیت تست رایگان</div></div></div></section>
<section class="section"><div class="section-head"><h2>📡 سرویس‌های من</h2><a class="btn secondary" href="{{ settings.bot_url }}">خرید سرویس</a></div>{% if services %}<div class="grid">{% for s in services|reverse %}<article class="card"><span class="tag">{{ s.status }}</span><h3>{{ s.product }}</h3><p>پلن: {{ s.level }}</p><p>حجم کل: {{ s.volume if s.volume else 'پس از اتصال پنل' }}</p><p>حجم باقی‌مانده: {{ s.remaining if s.remaining else 'پس از اتصال پنل' }}</p><p>تاریخ خرید: {{ s.created|stamp }}</p><p>انقضا: {{ s.expiry|stamp }}</p><div class="price">{{ s.price|money }}</div></article>{% endfor %}</div>{% else %}<div class="card empty">برای نمایش سرویس‌ها ابتدا حساب تلگرام را متصل کنید. اطلاعات حجم و انقضای واقعی پس از اتصال API پنل قابل دریافت است.</div>{% endif %}</section>
<section class="section"><h2>🧾 سفارش‌های من</h2><div class="table-wrap"><table><tr><th>محصول</th><th>مبلغ</th><th>وضعیت</th></tr>{% for x in completed|reverse %}<tr><td>{{ x.order.product }} / {{ x.order.level }}</td><td>{{ x.order.price|money }}</td><td>تکمیل‌شده</td></tr>{% endfor %}{% for x in delivery %}<tr><td>{{ x.order.product }} / {{ x.order.level }}</td><td>{{ x.order.price|money }}</td><td>در صف تحویل</td></tr>{% endfor %}{% for x in pending %}<tr><td>{{ x.order.product }} / {{ x.order.level }}</td><td>{{ x.order.price|money }}</td><td>در انتظار بررسی رسید</td></tr>{% endfor %}{% if not completed and not delivery and not pending %}<tr><td colspan="3" class="empty">سفارشی ثبت نشده است.</td></tr>{% endif %}</table></div></section>
<section class="section"><h2>💳 تراکنش‌های کیف پول</h2><div class="table-wrap"><table><tr><th>شرح</th><th>مبلغ</th><th>تاریخ</th></tr>{% for x in tx|reverse %}<tr><td>{{ x.description or x.type or 'تراکنش' }}</td><td>{{ x.amount|money }}</td><td>{{ x.created_at|stamp }}</td></tr>{% else %}<tr><td colspan="3" class="empty">تراکنشی ثبت نشده است.</td></tr>{% endfor %}</table></div></section>
<section class="section two-col"><div class="card"><h2>🔗 اتصال تلگرام</h2><p class="muted">در ربات دستور /link را بفرست و کد را اینجا ثبت کن.</p><a class="btn" href="/link">اتصال حساب</a></div><div class="card"><h2>🎧 پشتیبانی</h2><p class="muted">برای پیگیری مشکل از پشتیبانی کمک بگیر.</p><a class="btn secondary" href="https://t.me/{{ settings.support_handle|replace('@','') }}">تلگرام پشتیبانی</a><a class="btn secondary" href="/support">ثبت پیام در سایت</a></div></section></main><footer>HUNTER VPN STORE</footer></body></html>""",
        username=u["username"], telegram_status=telegram_status, balance_text=money(balance),
        services=services, completed=completed, pending=pending, delivery=delivery, tx=tx,
        trial_status=trial_status, token=csrf_token())

@app.template_filter("money")
def money_filter(v):
    return money(v)

@app.template_filter("stamp")
def stamp_filter(v):
    return stamp(v)

@app.route("/link", methods=["GET", "POST"])
@login_required
def link_telegram():
    message = ""
    if request.method == "POST":
        check_csrf()
        code = request.form.get("code", "").strip().upper()
        with connect_db() as con:
            row = con.execute("SELECT * FROM link_codes WHERE code=? AND used=0", (code,)).fetchone()
            if not row or float(row["expires_at"]) < time.time():
                message = "کد نامعتبر یا منقضی شده است."
            else:
                try:
                    con.execute("UPDATE users SET telegram_id=? WHERE id=?", (row["telegram_id"], session["user_id"]))
                    con.execute("UPDATE link_codes SET used=1 WHERE code=?", (code,))
                    message = "حساب تلگرام با موفقیت متصل شد."
                except Exception as e:
                    if e.__class__.__name__ not in ("IntegrityError", "UniqueViolation"):
                        raise
                    message = "این حساب تلگرام قبلاً به حساب دیگری متصل شده است."
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER</span></a><a href="/account">پنل کاربری</a></header><main class="wrap"><section class="panel form-panel"><h1>اتصال حساب تلگرام</h1><p class="muted">در ربات /link را ارسال کن و کد ۸ رقمی را وارد کن. کد ۱۰ دقیقه اعتبار دارد.</p>{% if message %}<p class="success">{{ message }}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{ token }}"><div class="field"><label>کد اتصال</label><input name="code" maxlength="16" required></div><button>اتصال حساب</button></form></section></main></body></html>""", message=message, token=csrf_token())

@app.route("/support", methods=["GET", "POST"])
@login_required
def support():
    message = ""
    if request.method == "POST":
        check_csrf()
        subject = request.form.get("subject", "").strip()[:100]
        body = request.form.get("body", "").strip()[:3000]
        if not subject or not body:
            message = "موضوع و متن پیام را کامل کن."
        else:
            with connect_db() as con:
                con.execute(
                    "INSERT INTO site_messages(user_id,subject,body) VALUES(?,?,?)",
                    (session["user_id"], subject, body)
                )
            message = "پیام شما با موفقیت ثبت شد."

    with connect_db() as con:
        rows = con.execute(
            "SELECT * FROM site_messages WHERE user_id=? ORDER BY id DESC LIMIT 20",
            (session["user_id"],)
        ).fetchall()

    return render_template_string("""<!doctype html>
<html lang="fa" dir="rtl">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
""" + STYLE + """<body>
<header>
<a class="brand" href="/">⚡ HUNTER</a>
<a href="/account">پنل کاربری</a>
</header>
<main class="wrap">
<section class="panel form-panel">
<h1>ثبت پیام پشتیبانی</h1>
{% if message %}<p class="success">{{ message }}</p>{% endif %}
<form method="post">
<input type="hidden" name="csrf" value="{{ token }}">
<div class="field"><label>موضوع</label>
<input name="subject" maxlength="100" required></div>
<div class="field"><label>پیام</label>
<textarea name="body" maxlength="3000" required></textarea></div>
<button>ارسال پیام</button>
</form>
</section>
<section class="section">
<h2>پیام‌ها و پاسخ‌های پشتیبانی</h2>
{% for x in rows %}
<div class="card">
<b>{{ x.subject }}</b>
<p>{{ x.body }}</p>
<span class="tag">{{ x.status }}</span>
<small class="muted">{{ x.created_at }}</small>
{% if x.admin_reply %}
<div class="card" style="margin-top:14px">
<b>پاسخ پشتیبانی HUNTER</b>
<p>{{ x.admin_reply }}</p>
<small class="muted">{{ x.replied_at or '' }}</small>
</div>
{% endif %}
</div>
{% else %}
<p class="muted">پیامی ثبت نشده است.</p>
{% endfor %}
</section>
</main></body></html>""",
        message=message, rows=rows, token=csrf_token())


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def admin_dashboard():
    d = load_store_data()
    users = d.get("users", {}) if isinstance(d.get("users"), dict) else {}
    balance = sum(int(u.get("balance", 0) or 0) for u in users.values() if isinstance(u, dict))
    with connect_db() as con:
        visits = con.execute("SELECT COUNT(*) AS count FROM site_visits").fetchone()["count"]
        regs = con.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
        linked = con.execute("SELECT COUNT(*) AS count FROM users WHERE telegram_id IS NOT NULL").fetchone()["count"]
        messages = con.execute("SELECT COUNT(*) AS count FROM site_messages WHERE status='جدید'").fetchone()["count"]
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/">⚡ HUNTER ADMIN</a><nav><a href="/account">حساب من</a><a href="/admin/appearance">🌌 پس‌زمینه زنده</a><a href="/admin/branding">🖼 مدیریت لوگوها</a><a href="/admin/settings">⚙️ تنظیمات سایت</a><a href="/admin/messages">📩 پیام‌های پشتیبانی</a><a href="/admin/analytics">📊 آمار بازدید و ثبت‌نام</a></nav></header><main class="wrap"><section class="section"><h1>⚙️ مدیریت فروشگاه</h1><div class="dashboard">
<div class="card"><div class="stat">{{ visits }}</div><div class="stat-label">بازدید صفحات</div></div><div class="card"><div class="stat">{{ regs }}</div><div class="stat-label">ثبت‌نام سایت</div></div><div class="card"><div class="stat">{{ linked }}</div><div class="stat-label">حساب تلگرام متصل</div></div><div class="card"><div class="stat">{{ users|length }}</div><div class="stat-label">مشتریان ربات</div></div><div class="card"><div class="stat">{{ balance|money }}</div><div class="stat-label">مجموع کیف پول</div></div><div class="card"><div class="stat">{{ pending }}</div><div class="stat-label">رسیدهای در انتظار</div></div><div class="card"><div class="stat">{{ deliveries }}</div><div class="stat-label">سفارش‌های در صف تحویل</div></div><div class="card"><div class="stat">{{ completed }}</div><div class="stat-label">سفارش‌های تکمیل‌شده</div></div><div class="card"><div class="stat">{{ messages }}</div><div class="stat-label">پیام‌های پشتیبانی جدید</div></div></div></section>
<section class="section grid"><a class="card dash-link" href="/admin/appearance"><h3>🌌 پس‌زمینه زنده</h3><p class="muted">آپلود تصویر و انتخاب افکت متحرک صفحه اصلی.</p></a><a class="card dash-link" href="/admin/branding"><h3>🖼 مدیریت لوگوها</h3><p class="muted">لوگوی سایت، تصویر ربات و کانال را بارگذاری کن.</p></a><a class="card dash-link" href="/admin/settings"><h3>⚙️ تنظیمات سایت</h3><p class="muted">لینک ربات، پشتیبانی و تنظیمات عمومی.</p></a><a class="card dash-link" href="/admin/messages"><h3>📩 پیام‌های پشتیبانی</h3><p class="muted">مشاهده پیام‌های ثبت‌شده مشتریان.</p></a><a class="card dash-link" href="/admin/analytics"><h3>📊 آمار بازدید و ثبت‌نام</h3><p class="muted">گزارش روزانه و آمار کلی سایت.</p></a><a class="card dash-link" href="/admin/orders"><h3>🧾 همه سفارش‌ها</h3><p class="muted">مشاهده سفارش‌های تکمیل‌شده و در انتظار.</p></a><a class="card dash-link" href="/admin/customers"><h3>👥 مشتریان سایت</h3><p class="muted">فهرست حساب‌ها و وضعیت اتصال تلگرام.</p></a><a class="card dash-link" href="/admin/trials"><h3>🎁 درخواست‌های تست</h3><p class="muted">وضعیت درخواست‌های تست رایگان ثبت‌شده در ربات.</p></a><a class="card dash-link" href="/admin/products"><h3>🛒 محصولات فروشگاه</h3><p class="muted">نمایش سرویس‌ها و قیمت‌های فعلی ربات.</p></a><div class="card"><h3>🔌 اتصال پنل VPN</h3><p class="muted">ساخت خودکار کانفیگ، حجم باقی‌مانده و تاریخ انقضا پس از اتصال API پنل فعال می‌شود.</p></div></section></main></body></html>""",
        visits=visits, regs=regs, linked=linked, users=users, balance=money(balance),
        pending=len(d.get("pending", {})), deliveries=len(d.get("awaiting_delivery", {})),
        completed=len(d.get("completed_orders", [])), messages=messages)

@app.route("/admin/customers")
@admin_required
def admin_customers():
    q = request.args.get("q", "").strip()[:80]
    with connect_db() as con:
        if q:
            like = f"%{q}%"
            rows = con.execute("SELECT id,username,created_at,telegram_id FROM users WHERE username LIKE ? OR CAST(telegram_id AS TEXT) LIKE ? ORDER BY id DESC LIMIT 200", (like, like)).fetchall()
        else:
            rows = con.execute("SELECT id,username,created_at,telegram_id FROM users ORDER BY id DESC LIMIT 200").fetchall()
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/admin">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER ADMIN</span></a><a href="/admin">بازگشت مدیریت</a></header><main class="wrap"><section class="section"><h1>👥 مشتریان سایت</h1><p class="muted">جست‌وجو با نام کاربری یا شناسه تلگرام · حداکثر ۲۰۰ نتیجه</p><form class="toolbar" method="get"><input name="q" value="{{ q }}" placeholder="نام کاربری یا Telegram ID"><button>جست‌وجو</button><a class="btn secondary" href="/admin/customers">پاک‌کردن</a></form><div class="table-wrap"><table><tr><th>شناسه</th><th>نام کاربری</th><th>تاریخ ثبت‌نام</th><th>اتصال تلگرام</th></tr>{% for x in rows %}<tr><td>{{ x.id }}</td><td>{{ x.username }}</td><td>{{ x.created_at }}</td><td>{{ x.telegram_id or 'متصل نشده' }}</td></tr>{% else %}<tr><td colspan="4" class="empty">مشتری ثبت نشده است.</td></tr>{% endfor %}</table></div></section></main></body></html>""", rows=rows, q=q)

@app.route("/admin/trials")
@admin_required
def admin_trials():
    d = load_store_data()
    trials = d.get("trial_requests", {}) if isinstance(d.get("trial_requests"), dict) else {}
    rows = sorted(trials.values(), key=lambda x: float(x.get("created_at", 0)), reverse=True)
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/admin">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER ADMIN</span></a><a href="/admin">بازگشت مدیریت</a></header><main class="wrap"><section class="section"><h1>🎁 درخواست‌های تست رایگان</h1><p class="muted">بررسی و تحویل تست از طریق ربات انجام می‌شود.</p><div class="table-wrap"><table><tr><th>شناسه تلگرام</th><th>حجم درخواستی</th><th>وضعیت</th><th>تاریخ درخواست</th></tr>{% for x in rows %}<tr><td>{{ x.uid }}</td><td>{{ x.volume_mb }} MB</td><td>{{ x.status }}</td><td>{{ x.created_at|stamp }}</td></tr>{% else %}<tr><td colspan="4" class="empty">درخواستی ثبت نشده است.</td></tr>{% endfor %}</table></div></section></main></body></html>""", rows=rows)

@app.route("/admin/products")
@admin_required
def admin_products():
    d = load_store_data()
    products = d.get("products", {}) if isinstance(d.get("products"), dict) else {}
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/admin">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER ADMIN</span></a><a href="/admin">بازگشت مدیریت</a></header><main class="wrap"><section class="section"><h1>🛒 محصولات فروشگاه</h1><div class="grid">{% for name,p in products.items() %}<article class="card"><h3>{{ name }}</h3><p class="muted">{{ p.get('description','') }}</p>{% for level,price in p.get('levels',{}).items() %}<p class="price">{{ level }} · {{ price|money }}</p>{% endfor %}{% if p.get('price_per_gb') %}<p class="price">هر گیگابایت · {{ p.price_per_gb|money }}</p>{% endif %}<span class="tag">فعال در ربات</span></article>{% else %}<div class="card empty">محصولی ثبت نشده است.</div>{% endfor %}</div></section></main></body></html>""", products=products)

def save_upload(field, setting_key):
    f = request.files.get(field)
    if not f or not f.filename:
        return None
    filename = secure_filename(f.filename)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("فقط PNG، JPG، JPEG و WEBP مجاز است.")
    new_name = f"{setting_key}_{secrets.token_hex(6)}.{ext}"
    f.save(UPLOAD_DIR / new_name)
    old = get_settings().get(setting_key, "")
    set_setting(setting_key, new_name)
    if old:
        try:
            (UPLOAD_DIR / old).unlink(missing_ok=True)
        except OSError:
            pass
    return new_name

@app.route("/admin/branding", methods=["GET", "POST"])
@admin_required
def admin_branding():
    message = ""
    if request.method == "POST":
        check_csrf()
        try:
            for field, key in (("site_logo", "site_logo"), ("bot_logo", "bot_logo"), ("channel_logo", "channel_logo")):
                save_upload(field, key)
            logo_size = request.form.get("site_logo_size", "80")
            if logo_size not in ("56", "64", "72", "80", "96", "112", "128"):
                raise ValueError("اندازه انتخاب‌شده معتبر نیست.")
            set_setting("site_logo_size", logo_size)
            message = "تصاویر و اندازه لوگو ذخیره شدند."
        except ValueError as exc:
            message = str(exc)
    s = get_settings()
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/admin">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER ADMIN</span></a><a href="/admin">بازگشت مدیریت</a></header><main class="wrap"><section class="panel"><h1>🖼 مدیریت لوگو و تصاویر</h1><p class="muted">تصاویر را با فرمت PNG/JPG/WEBP و حداکثر ۳ مگابایت بارگذاری کن.</p>{% if message %}<p class="success">{{ message }}</p>{% endif %}<form method="post" enctype="multipart/form-data"><input type="hidden" name="csrf" value="{{ token }}"><div class="field"><label>اندازه لوگوی سایت</label><select name="site_logo_size">{% for size in [56,64,72,80,96,112,128] %}<option value="{{ size }}" {% if s.get("site_logo_size","80")|int == size %}selected{% endif %}>{{ size }} پیکسل</option>{% endfor %}</select></div><div class="two-col">{% for key,label in [('site_logo','لوگوی سایت'),('bot_logo','تصویر ربات تلگرام'),('channel_logo','تصویر کانال تلگرام')] %}<div class="card"><h3>{{ label }}</h3>{% if s[key] %}<img class="logo-preview" src="{{ url_for('static',filename='uploads/'+s[key]) }}"><p><a href="{{ url_for('static',filename='uploads/'+s[key]) }}" target="_blank" rel="noopener">نمایش / دریافت تصویر</a></p>{% else %}<div class="logo-preview">⚡</div>{% endif %}<input type="file" name="{{ key }}" accept=".png,.jpg,.jpeg,.webp"></div>{% endfor %}</div><button>ذخیره تصاویر</button></form><p class="muted">لوگوی سایت خودکار نمایش داده می‌شود. لوگوی سایت در سربرگ تمام صفحه‌ها نمایش داده می‌شود. تصویر ربات و کانال برای دریافت و بارگذاری در پروفایل تلگرام آماده می‌شوند؛ تغییر خودکار عکس پروفایل تلگرام بدون دسترسی رسمی جداگانه انجام نمی‌شود.</p></section></main></body></html>""", message=message, s=s, token=csrf_token())



@app.route("/admin/appearance", methods=["GET", "POST"])
@admin_required
def admin_appearance():
    message = ""
    if request.method == "POST":
        check_csrf()
        try:
            save_upload("background_image", "background_image")
            enabled = "1" if request.form.get("background_enabled") == "1" else "0"
            effect = request.form.get("background_effect", "zoom")
            if effect not in ("zoom", "particles", "soft"):
                effect = "zoom"
            set_setting("background_enabled", enabled)
            set_setting("background_effect", effect)
            message = "تنظیمات پس‌زمینه ذخیره شد."
        except ValueError as exc:
            message = str(exc)

    s = get_settings()
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>پس‌زمینه زنده HUNTER</title>""" + STYLE + """<body>
<header><a class="brand" href="/admin">⚡ HUNTER ADMIN</a><a href="/admin">بازگشت مدیریت</a></header>
<main class="wrap"><section class="panel" style="margin:28px auto">
<h1>🌌 مدیریت پس‌زمینه زنده</h1>
<p class="muted">تصویر پس‌زمینه را انتخاب کن و افکت دلخواهت را فعال کن.</p>
{% if message %}<p class="success">{{ message }}</p>{% endif %}
<form method="post" enctype="multipart/form-data">
<input type="hidden" name="csrf" value="{{ token }}">
<div class="field"><label>تصویر پس‌زمینه (PNG / JPG / WEBP، حداکثر ۳ مگابایت)</label>
<input id="background-file" type="file" name="background_image" accept=".png,.jpg,.jpeg,.webp">
</div>
<div class="card" style="margin:15px 0;text-align:center">
<h3>پیش‌نمایش تصویر</h3>
{% if s.get('background_image') %}
<img id="background-preview" src="{{ url_for('static',filename='uploads/'+s.get('background_image')) }}" style="width:100%;max-height:260px;object-fit:cover;border-radius:12px">
{% else %}
<img id="background-preview" alt="پیش‌نمایش تصویر" style="display:none;width:100%;max-height:260px;object-fit:cover;border-radius:12px">
<p id="background-empty" class="muted">هنوز تصویری انتخاب نشده است.</p>
{% endif %}
</div>
<div class="field"><label><input type="checkbox" name="background_enabled" value="1" {% if s.get('background_enabled') == '1' %}checked{% endif %}> فعال‌سازی پس‌زمینه زنده در صفحه اصلی</label></div>
<div class="field"><label>نوع انیمیشن</label>
<select name="background_effect">
<option value="zoom" {% if s.get('background_effect','zoom') == 'zoom' %}selected{% endif %}>زوم آرام و حرکت دوربین</option>
<option value="particles" {% if s.get('background_effect') == 'particles' %}selected{% endif %}>نور و ذرات شناور</option>
<option value="soft" {% if s.get('background_effect') == 'soft' %}selected{% endif %}>حرکت بسیار آرام</option>
</select></div>
<button type="submit">ذخیره تنظیمات</button>
</form>
</section></main>
<script>
const bgInput=document.getElementById('background-file');
const bgPreview=document.getElementById('background-preview');
const bgEmpty=document.getElementById('background-empty');
if(bgInput&&bgPreview){bgInput.addEventListener('change',function(){
 const file=this.files&&this.files[0];if(!file)return;
 if(bgPreview.dataset.previewUrl)URL.revokeObjectURL(bgPreview.dataset.previewUrl);
 const url=URL.createObjectURL(file);bgPreview.src=url;bgPreview.dataset.previewUrl=url;
 bgPreview.style.display='block';if(bgEmpty)bgEmpty.style.display='none';
});}
</script>
</body></html>""", message=message, s=s, token=csrf_token())


@app.route("/admin/messages", methods=["GET", "POST"])
@admin_required
def admin_messages():
    message = ""
    if request.method == "POST":
        check_csrf()
        reply = request.form.get("reply", "").strip()[:3000]
        try:
            message_id = int(request.form.get("message_id", "0"))
        except (TypeError, ValueError):
            message_id = 0

        if not message_id or not reply:
            message = "متن پاسخ را وارد کن."
        else:
            with connect_db() as con:
                con.execute(
                    "UPDATE site_messages SET admin_reply=?, status=?, replied_at=CURRENT_TIMESTAMP WHERE id=?",
                    (reply, "پاسخ داده شد", message_id)
                )
            message = "پاسخ با موفقیت ثبت شد."

    with connect_db() as con:
        rows = con.execute(
            "SELECT m.*,u.username FROM site_messages m JOIN users u ON u.id=m.user_id ORDER BY m.id DESC LIMIT 100"
        ).fetchall()

    return render_template_string("""<!doctype html>
<html lang="fa" dir="rtl">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
""" + STYLE + """<body>
<header>
<a class="brand" href="/admin">⚡ HUNTER ADMIN</a>
<a href="/admin">بازگشت مدیریت</a>
</header>
<main class="wrap"><section class="section">
<h1>📩 پیام‌های پشتیبانی سایت</h1>
{% if message %}<p class="success">{{ message }}</p>{% endif %}
{% for x in rows %}
<article class="card">
<b>{{ x.username }} · {{ x.subject }}</b>
<p>{{ x.body }}</p>
<span class="tag">{{ x.status }}</span>
<small class="muted">{{ x.created_at }}</small>
{% if x.admin_reply %}
<div class="card" style="margin-top:12px">
<b>پاسخ ثبت‌شده:</b>
<p>{{ x.admin_reply }}</p>
<small class="muted">{{ x.replied_at or '' }}</small>
</div>
{% endif %}
<form method="post" style="margin-top:14px">
<input type="hidden" name="csrf" value="{{ token }}">
<input type="hidden" name="message_id" value="{{ x.id }}">
<div class="field"><label>پاسخ به مشتری</label>
<textarea name="reply" maxlength="3000" required>{{ x.admin_reply or '' }}</textarea>
</div>
<button>ثبت و ارسال پاسخ</button>
</form>
</article>
{% else %}
<div class="card empty">پیامی ثبت نشده است.</div>
{% endfor %}
</section></main></body></html>""",
        rows=rows, message=message, token=csrf_token())


@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():
    message = ""
    if request.method == "POST":
        check_csrf()
        bot_url = request.form.get("bot_url", "").strip()
        support = request.form.get("support_handle", "").strip().lstrip("@")
        if not bot_url.startswith(("https://t.me/", "http://t.me/")):
            message = "لینک ربات باید با https://t.me/ شروع شود."
        elif not re.fullmatch(r"[A-Za-z0-9_]{3,64}", support):
            message = "آیدی پشتیبانی معتبر نیست."
        else:
            set_setting("bot_url", bot_url)
            set_setting("support_handle", "@" + support)
            message = "تنظیمات ذخیره شد."
    s = get_settings()
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/admin">{% if settings.site_logo %}<img src="{{ url_for('static',filename='uploads/'+settings.site_logo) }}">{% else %}<span class="brand-mark">⚡</span>{% endif %}<span>HUNTER ADMIN</span></a><a href="/admin">بازگشت مدیریت</a></header><main class="wrap"><section class="panel form-panel"><h1>تنظیمات سایت</h1>{% if message %}<p class="success">{{ message }}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{ token }}"><div class="field"><label>لینک ربات تلگرام</label><input name="bot_url" value="{{ s.bot_url }}" required></div><div class="field"><label>آیدی پشتیبانی بدون @</label><input name="support_handle" value="{{ s.support_handle|replace('@','') }}" required></div><button>ذخیره تنظیمات</button></form></section></main></body></html>""", message=message, s=s, token=csrf_token())


@app.route("/admin/orders")
@admin_required
def admin_orders():
    d = load_store_data()
    completed = d.get("completed_orders", []) if isinstance(d.get("completed_orders"), list) else []
    pending_map = d.get("pending", {}) if isinstance(d.get("pending"), dict) else {}
    delivery_map = d.get("awaiting_delivery", {}) if isinstance(d.get("awaiting_delivery"), dict) else {}
    rows = []
    for item in completed:
        order = item.get("order", {}) or {}
        rows.append({"uid": item.get("uid", "—"), "product": order.get("product", "سرویس"), "level": order.get("level", "—"), "price": order.get("price", 0), "status": "تکمیل‌شده", "date": item.get("created_at") or item.get("date") or item.get("delivered_at")})
    for item in delivery_map.values():
        order = item.get("order", {}) or {}
        rows.append({"uid": item.get("uid", "—"), "product": order.get("product", "سرویس"), "level": order.get("level", "—"), "price": order.get("price", 0), "status": "در صف تحویل", "date": item.get("created_at") or item.get("date")})
    for item in pending_map.values():
        order = item.get("order", {}) or {}
        rows.append({"uid": item.get("uid", "—"), "product": order.get("product", "سرویس"), "level": order.get("level", "—"), "price": order.get("price", 0), "status": "در انتظار بررسی رسید", "date": item.get("created_at") or item.get("date")})
    rows.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/admin">⚡ HUNTER ADMIN</a><a href="/admin">بازگشت مدیریت</a></header><main class="wrap"><section class="section"><h1>🧾 همه سفارش‌ها</h1><p class="muted">اطلاعات از فایل داده فعلی ربات خوانده می‌شود؛ وضعیت‌ها در این صفحه فقط نمایش داده می‌شوند.</p><div class="table-wrap"><table><tr><th>شناسه تلگرام</th><th>محصول</th><th>پلن</th><th>مبلغ</th><th>وضعیت</th><th>تاریخ</th></tr>{% for x in rows %}<tr><td>{{ x.uid }}</td><td>{{ x.product }}</td><td>{{ x.level }}</td><td>{{ x.price|money }}</td><td>{{ x.status }}</td><td>{{ x.date|stamp }}</td></tr>{% else %}<tr><td colspan="6" class="empty">سفارشی پیدا نشد.</td></tr>{% endfor %}</table></div></section></main></body></html>""", rows=rows)

@app.route("/admin/analytics")
@admin_required
def admin_analytics():
    with connect_db() as con:
        if os.getenv("DATABASE_URL", "").strip():
            visits = con.execute("SELECT created_at::date AS day, COUNT(*) AS total FROM site_visits WHERE created_at >= CURRENT_TIMESTAMP - INTERVAL '6 days' GROUP BY created_at::date ORDER BY day DESC").fetchall()
            registrations = con.execute("SELECT created_at::date AS day, COUNT(*) AS total FROM users WHERE created_at >= CURRENT_TIMESTAMP - INTERVAL '6 days' GROUP BY created_at::date ORDER BY day DESC").fetchall()
        else:
            visits = con.execute("SELECT date(created_at) AS day, COUNT(*) AS total FROM site_visits WHERE created_at >= datetime('now','-6 days') GROUP BY date(created_at) ORDER BY day DESC").fetchall()
            registrations = con.execute("SELECT date(created_at) AS day, COUNT(*) AS total FROM users WHERE created_at >= datetime('now','-6 days') GROUP BY date(created_at) ORDER BY day DESC").fetchall()
        total_visits = con.execute("SELECT COUNT(*) AS count FROM site_visits").fetchone()["count"]
        if os.getenv("DATABASE_URL", "").strip():
            today_visits = con.execute("SELECT COUNT(*) AS count FROM site_visits WHERE created_at::date=CURRENT_DATE").fetchone()["count"]
        else:
            today_visits = con.execute("SELECT COUNT(*) AS count FROM site_visits WHERE date(created_at)=date('now')").fetchone()["count"]
        total_users = con.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    return render_template_string("""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + STYLE + """<body><header><a class="brand" href="/admin">⚡ HUNTER ADMIN</a><a href="/admin">بازگشت مدیریت</a></header><main class="wrap"><section class="section"><h1>📊 آمار سایت</h1><div class="dashboard"><div class="card"><div class="stat">{{ total_visits }}</div><div class="stat-label">کل بازدیدهای ثبت‌شده</div></div><div class="card"><div class="stat">{{ today_visits }}</div><div class="stat-label">بازدید امروز (UTC)</div></div><div class="card"><div class="stat">{{ total_users }}</div><div class="stat-label">کل ثبت‌نام‌ها</div></div></div><div class="two-col section"><div class="card"><h2>بازدید روزانه · ۷ روز اخیر</h2>{% for x in visits %}<p>{{ x.day }} <b class="price">{{ x.total }}</b></p>{% else %}<p class="muted">هنوز آماری ثبت نشده است.</p>{% endfor %}</div><div class="card"><h2>ثبت‌نام روزانه · ۷ روز اخیر</h2>{% for x in registrations %}<p>{{ x.day }} <b class="price">{{ x.total }}</b></p>{% else %}<p class="muted">هنوز ثبت‌نامی انجام نشده است.</p>{% endfor %}</div></div><p class="mini">زمان‌بندی دیتابیس بر اساس UTC است. بازدیدهای ثبت‌شده شامل درخواست صفحات غیر استاتیک می‌شود.</p></section></main></body></html>""", visits=visits, registrations=registrations, total_visits=total_visits, today_visits=today_visits, total_users=total_users)

@app.errorhandler(413)
def too_large(_):
    return "حجم فایل بیشتر از ۳ مگابایت است.", 413

@app.errorhandler(403)
def forbidden(_):
    return "دسترسی به این بخش مجاز نیست.", 403

def migrate_message_replies():
    with connect_db() as con:
        if os.getenv("DATABASE_URL", "").strip():
            con.execute("ALTER TABLE site_messages ADD COLUMN IF NOT EXISTS admin_reply TEXT")
            con.execute("ALTER TABLE site_messages ADD COLUMN IF NOT EXISTS replied_at TIMESTAMP")
        else:
            cols = {r["name"] for r in con.execute("PRAGMA table_info(site_messages)")}
            if "admin_reply" not in cols:
                con.execute("ALTER TABLE site_messages ADD COLUMN admin_reply TEXT")
            if "replied_at" not in cols:
                con.execute("ALTER TABLE site_messages ADD COLUMN replied_at TEXT")



init_db()
migrate_message_replies()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
