import os
import sqlite3
from pathlib import Path
from functools import wraps

from flask import (
    Flask, request, redirect, url_for,
    session, render_template_string, flash
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)

BASE = Path(__file__).resolve().parent
DB = BASE / "menuora.db"

app = Flask(__name__)
APP_ENV = os.environ.get("APP_ENV", "development")
SECRET_KEY = os.environ.get("SECRET_KEY")

if APP_ENV == "production":
    if not SECRET_KEY:
        raise RuntimeError("Set SECRET_KEY in hosting environment.")
    if not os.environ.get("ADMIN_USERNAME") or not os.environ.get("ADMIN_PASSWORD"):
        raise RuntimeError("Set ADMIN_USERNAME and ADMIN_PASSWORD in hosting environment.")

app.secret_key = SECRET_KEY or "menuora-local-development-key"

# RESTAURANT SETTINGS
RESTAURANT_NAME = "MENUORA RESTAURANT"
WHATSAPP_NUMBER = "250700000000"

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")

STYLE = """
<style>
*{box-sizing:border-box}
body{margin:0;background:#f7f6f2;color:#152238;
font-family:Arial,sans-serif}
header{background:#101b2d;color:white;padding:20px 0}
.container{width:92%;max-width:1050px;margin:auto}
.nav{display:flex;justify-content:space-between;align-items:center}
.logo{font-size:25px;font-weight:bold;color:white;text-decoration:none}
.logo span{color:#d9a441}
.navlinks{display:flex;align-items:center;gap:18px}
.navlinks a{color:white;text-decoration:none;font-size:14px}
.login-btn{background:#d9a441;color:#101b2d!important;
padding:11px 15px;border-radius:7px;font-weight:bold}
.hero{background:#101b2d;color:white;text-align:center;padding:65px 15px}
.hero h1{font-size:clamp(38px,8vw,64px);margin:15px 0}
.hero p{color:#cbd2dc}
.gold-btn{display:inline-block;background:#d9a441;color:#101b2d;
padding:13px 20px;border-radius:7px;text-decoration:none;
font-weight:bold;margin-top:12px}
.section{padding:40px 0}
.section h2{font-size:30px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:20px}
.food{background:white;border-radius:12px;overflow:hidden;
box-shadow:0 4px 18px #0000000d}
.food img{width:100%;height:175px;object-fit:cover}
.food-content{padding:16px}
.food p{color:#737b87;line-height:1.5}
.price{font-weight:bold;color:#a36e12;font-size:19px}
.order{display:block;background:#101b2d;color:white;text-align:center;
padding:11px;border-radius:7px;text-decoration:none;margin-top:14px}
.panel{background:white;max-width:480px;margin:45px auto;
padding:28px;border-radius:13px;box-shadow:0 5px 25px #0000000d}
.panel h1,.panel h2{margin-top:0}
label{display:block;font-weight:bold;font-size:14px;margin-top:14px}
input,textarea,select{width:100%;padding:13px;margin-top:7px;
border:1px solid #d9dce1;border-radius:7px;font-size:15px}
button{cursor:pointer}
.submit{width:100%;background:#101b2d;color:white;border:0;
padding:14px;border-radius:7px;font-weight:bold;margin-top:20px}
.flash{padding:12px;background:#fff0d6;color:#805500;
border-radius:7px;margin:12px 0}
.error{background:#ffe3e3;color:#a00000}
.admin-links{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0}
.admin-links a{background:#d9a441;color:#101b2d;padding:12px;
border-radius:7px;text-decoration:none;font-weight:bold}
table{width:100%;border-collapse:collapse;background:white}
td,th{padding:12px;text-align:left;border-bottom:1px solid #eee}
footer{background:#101b2d;color:#cbd2dc;text-align:center;padding:30px}
.back{display:inline-block;margin-top:20px;color:#152238}
@media(max-width:520px){
 .navlinks{gap:9px}.navlinks a{font-size:12px}
 .logo{font-size:20px}.login-btn{padding:9px}
}
</style>
"""

def get_db():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS admins(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS settings(
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            price INTEGER NOT NULL,
            image TEXT,
            available INTEGER DEFAULT 1
        )
    """)

    admin = db.execute(
        "SELECT id FROM admins WHERE username=?",
        (ADMIN_USERNAME,)
    ).fetchone()

    if not admin:
        db.execute(
            "INSERT INTO admins(username,password) VALUES(?,?)",
            (ADMIN_USERNAME, generate_password_hash(ADMIN_PASSWORD))
        )

    count = db.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    if count == 0:
        samples = [
            ("Classic Burger", "Food", "Fresh burger with cheese.", 6500,
             "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=700"),
            ("Chicken Pizza", "Food", "Pizza with chicken and cheese.", 12000,
             "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=700"),
            ("Grilled Chicken", "Food", "Delicious grilled chicken.", 9000,
             "https://images.unsplash.com/photo-1532550907401-a500c9a57435?w=700"),
            ("Fresh Juice", "Drinks", "Refreshing natural fruit juice.", 3000,
             "https://images.unsplash.com/photo-1600271886742-f049cd451bba?w=700"),
            ("Chocolate Cake", "Desserts", "Delicious chocolate cake.", 4500,
             "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=700")
        ]
        db.executemany("""
            INSERT INTO products(name,category,description,price,image)
            VALUES(?,?,?,?,?)
        """, samples)

    db.commit()
    db.close()


def get_restaurant_settings():
    db = get_db()
    rows = db.execute("SELECT key, value FROM settings").fetchall()
    db.close()

    saved = {row["key"]: row["value"] for row in rows}

    return {
        "name": saved.get("restaurant_name", RESTAURANT_NAME),
        "whatsapp": saved.get("whatsapp", WHATSAPP_NUMBER),
        "tagline": saved.get(
            "tagline", "Fresh food. Beautiful moments."
        )
    }

def render_page(content, title="MENUORA"):
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>{{ title }}</title>
      """ + STYLE + """
    </head>
    <body>{{ content|safe }}</body>
    </html>
    """, content=content, title=title)

def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "admin" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    db = get_db()
    products = db.execute(
        "SELECT * FROM products WHERE available=1 ORDER BY category,name"
    ).fetchall()
    db.close()

    categories = {}
    for product in products:
        categories.setdefault(product["category"], []).append(product)

    settings = get_restaurant_settings()

    content = render_template_string("""
    <style>
    .public-home{background:#f7f7f5;color:#17243a}
    .public-home *{box-sizing:border-box}
    .public-nav{background:#101d32;color:white}
    .public-nav .nav{min-height:76px}
    .public-logo{font-size:25px;font-weight:900;color:white;
      text-decoration:none;letter-spacing:1px}
    .public-logo span{color:#d9aa50}
    .public-links{display:flex;align-items:center;gap:24px}
    .public-links a{color:white;text-decoration:none;font-size:14px}
    .public-links .admin-link{background:#d9aa50;color:#101d32;
      padding:11px 17px;border-radius:7px;font-weight:800}
    .premium-hero{background:linear-gradient(115deg,#101d32,#203653);
      color:white;padding:95px 20px 100px;text-align:center;
      position:relative;overflow:hidden}
    .premium-hero:before{content:"";position:absolute;width:300px;
      height:300px;border:1px solid #ffffff18;border-radius:50%;
      top:-160px;left:-100px}
    .premium-hero:after{content:"";position:absolute;width:350px;
      height:350px;border:1px solid #ffffff18;border-radius:50%;
      bottom:-240px;right:-100px}
    .hero-inner{position:relative;z-index:1;max-width:760px;margin:auto}
    .hero-label{color:#e4bd72;font-size:12px;font-weight:900;
      letter-spacing:4px;text-transform:uppercase}
    .premium-hero h1{font-family:Georgia,serif;font-size:clamp(42px,7vw,76px);
      line-height:1.08;margin:23px 0 18px}
    .premium-hero h1 span{color:#e4bd72}
    .premium-hero p{color:#d5dbe5;font-size:17px;line-height:1.8;
      margin:0 auto 30px;max-width:580px}
    .gold-btn{display:inline-block;background:#d9aa50;color:#101d32;
      padding:15px 25px;border-radius:7px;text-decoration:none;
      font-weight:900;transition:.2s}
    .gold-btn:hover{background:#edc779;transform:translateY(-2px)}
    .menu-section{max-width:1150px;margin:auto;padding:65px 20px}
    .menu-intro{text-align:center;margin-bottom:35px}
    .menu-intro small{color:#b18435;font-weight:900;letter-spacing:3px}
    .menu-intro h2{font-family:Georgia,serif;font-size:38px;margin:12px 0}
    .menu-intro p{color:#7b8491}
    .category-nav{display:flex;justify-content:center;flex-wrap:wrap;
      gap:10px;margin:25px 0 45px}
    .category-nav a{padding:10px 17px;border:1px solid #e5e2db;
      border-radius:30px;color:#17243a;text-decoration:none;
      background:white;font-size:13px;font-weight:800}
    .category-nav a:hover{background:#101d32;color:white}
    .category-block{margin-bottom:48px;scroll-margin-top:25px}
    .category-title{font-family:Georgia,serif;font-size:27px;
      border-bottom:1px solid #e6e3dc;padding-bottom:13px;margin-bottom:22px}
    .food-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));
      gap:23px}
    .food-card{background:white;border-radius:13px;overflow:hidden;
      border:1px solid #eeeae2;box-shadow:0 8px 25px #14213a0a;
      transition:.25s}
    .food-card:hover{transform:translateY(-5px);
      box-shadow:0 15px 35px #14213a16}
    .food-image{width:100%;height:210px;object-fit:cover;display:block;
      background:#e9e5dc}
    .food-placeholder{height:210px;background:linear-gradient(135deg,
      #e9e2d3,#c9b88f);display:flex;align-items:center;
      justify-content:center;font-size:48px}
    .food-content{padding:21px}
    .food-content h3{font-family:Georgia,serif;font-size:21px;
      margin:0 0 9px}
    .food-description{color:#7c8490;font-size:13px;line-height:1.7;
      min-height:42px;margin:0 0 17px}
    .food-bottom{display:flex;justify-content:space-between;
      align-items:center;gap:10px;margin-bottom:17px}
    .food-price{color:#a97825;font-weight:900;font-size:18px}
    .order-btn{display:block;text-align:center;background:#101d32;
      color:white;text-decoration:none;padding:12px;border-radius:7px;
      font-weight:800;font-size:13px}
    .order-btn:hover{background:#d9aa50;color:#101d32}
    .empty-menu{text-align:center;padding:35px;background:white;
      border-radius:12px;color:#777}
    .public-footer{background:#101d32;color:white;text-align:center;
      padding:42px 20px}
    .public-footer h3{font-family:Georgia,serif;font-size:25px;margin:0 0 10px}
    .public-footer p{color:#c5ceda;font-size:13px;line-height:1.8}
    .footer-gold{color:#e4bd72}
    @media(max-width:850px){
      .food-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
    }
    @media(max-width:600px){
      .public-nav .nav{padding:15px 0;gap:12px}
      .public-logo{font-size:20px}
      .public-links{gap:12px}
      .public-links a{font-size:12px}
      .public-links .admin-link{padding:9px 10px}
      .premium-hero{padding:75px 18px}
      .premium-hero p{font-size:15px}
      .menu-section{padding:48px 15px}
      .menu-intro h2{font-size:31px}
      .food-grid{grid-template-columns:1fr;gap:17px}
      .food-image,.food-placeholder{height:225px}
    }
    </style>

    <div class="public-home">
      <header class="public-nav">
        <div class="container nav">
          <a class="public-logo" href="/">{{ restaurant }}<span>.</span></a>
          <div class="public-links">
            <a href="#menu">Our Menu</a>
            <a class="admin-link" href="{{ url_for('login') }}">Admin Login</a>
          </div>
        </div>
      </header>

      <section class="premium-hero">
        <div class="hero-inner">
          <div class="hero-label">Welcome to {{ restaurant }}</div>
          <h1>Good Food.<br><span>Beautiful Moments.</span></h1>
          <p>{{ tagline }}</p>
          <a class="gold-btn" href="#menu">Explore Our Menu &nbsp; →</a>
        </div>
      </section>

      <main class="menu-section" id="menu">
        <div class="menu-intro">
          <small>MADE WITH CARE</small>
          <h2>Discover Our Menu</h2>
          <p>Explore our selection and find your next favourite meal.</p>
        </div>

        {% if categories %}
        <nav class="category-nav">
          {% for category in categories %}
          <a href="#cat-{{ loop.index }}">{{ category }}</a>
          {% endfor %}
        </nav>

        {% for category, items in categories.items() %}
        <section class="category-block" id="cat-{{ loop.index }}">
          <h2 class="category-title">{{ category }}</h2>
          <div class="food-grid">
            {% for p in items %}
            <article class="food-card">
              {% if p.image %}
              <img class="food-image" src="{{ p.image }}"
                   alt="{{ p.name }}" loading="lazy"
                   onerror="this.style.display='none'">
              {% else %}
              <div class="food-placeholder">🍽️</div>
              {% endif %}
              <div class="food-content">
                <h3>{{ p.name }}</h3>
                <p class="food-description">{{ p.description }}</p>
                <div class="food-bottom">
                  <span class="food-price">RWF {{ "{:,}".format(p.price) }}</span>
                </div>
                <a class="order-btn" target="_blank" rel="noopener"
                   href="https://wa.me/{{ whatsapp }}?text={{ ('Hello, I would like to order ' + p.name)|urlencode }}">
                  Order on WhatsApp →
                </a>
              </div>
            </article>
            {% endfor %}
          </div>
        </section>
        {% endfor %}
        {% else %}
        <div class="empty-menu">
          <h3>Our menu is being prepared.</h3>
          <p>Please check back soon.</p>
        </div>
        {% endif %}
      </main>

      <footer class="public-footer">
        <h3>{{ restaurant }}</h3>
        <p>{{ tagline }}</p>
        <p class="footer-gold">© 2026 {{ restaurant }}. All rights reserved.</p>
      </footer>
    </div>
    """, categories=categories,
       whatsapp=settings["whatsapp"],
       restaurant=settings["name"],
       tagline=settings["tagline"])

    return render_page(content, "Home")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        admin = db.execute(
            "SELECT * FROM admins WHERE username=?",
            (username,)
        ).fetchone()
        db.close()

        if admin and check_password_hash(admin["password"], password):
            session.clear()
            session["admin"] = admin["username"]
            return redirect(url_for("dashboard"))

        error = "Incorrect username or password."

    content = render_template_string("""
    <div class="panel">
      <h2>Administrator Login</h2>
      <p>Sign in to manage your restaurant menu.</p>

      {% if error %}
        <div class="flash error">{{ error }}</div>
      {% endif %}

      <form method="POST" action="{{ url_for('login') }}">
        <label>Username</label>
        <input type="text" name="username"
               placeholder="Enter administrator username" required>

        <label>Password</label>
        <input type="password" name="password"
               placeholder="Enter administrator password" required>

        <button class="submit" type="submit">Login to Dashboard</button>
      </form>

      <a class="back" href="/">← Return to website</a>
    </div>
    """, error=error)

    return render_page(content, "Administrator Login")


@app.route("/admin")
@admin_required
def dashboard():
    db = get_db()

    products = db.execute(
        "SELECT * FROM products ORDER BY id DESC"
    ).fetchall()

    total_products = db.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    available_products = db.execute(
        "SELECT COUNT(*) FROM products WHERE available=1"
    ).fetchone()[0]

    unavailable_products = total_products - available_products

    total_categories = db.execute(
        "SELECT COUNT(DISTINCT category) FROM products"
    ).fetchone()[0]

    db.close()

    content = render_template_string("""
    <style>
    .admin-page{padding:35px 0 60px}
    .admin-top{display:flex;justify-content:space-between;
    align-items:center;flex-wrap:wrap;gap:15px;margin-bottom:28px}
    .admin-top h1{font-size:30px;margin:0}
    .admin-top p{color:#788292;margin:8px 0}
    .admin-actions{display:flex;gap:10px;flex-wrap:wrap}
    .admin-actions a{padding:11px 15px;border-radius:8px;
    text-decoration:none;font-weight:bold;font-size:13px}
    .primary-action{background:#d9a441;color:#101b2d}
    .secondary-action{background:#101b2d;color:white}
    .stats{display:grid;grid-template-columns:repeat(4,1fr);
    gap:15px;margin:25px 0 35px}
    .stat{background:white;padding:22px;border-radius:13px;
    box-shadow:0 4px 18px #00000008;border:1px solid #eee}
    .stat small{color:#7b8491;font-weight:bold}
    .stat h2{font-size:30px;margin:12px 0 0;color:#101b2d}
    .stat-label{font-size:12px;color:#8a929d;margin-top:5px}
    .menu-panel{background:white;border-radius:13px;
    padding:22px;box-shadow:0 4px 18px #00000008}
    .menu-heading{display:flex;justify-content:space-between;
    align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:18px}
    .menu-heading h2{font-size:21px;margin:0}
    .menu-heading span{color:#7b8491;font-size:13px}
    .table-wrap{overflow-x:auto}
    .admin-table{min-width:650px}
    .admin-table th{background:#f7f8fa;color:#667080;
    font-size:12px;text-transform:uppercase}
    .admin-table td{font-size:14px}
    .status{display:inline-block;padding:6px 10px;
    border-radius:20px;font-size:11px;font-weight:bold}
    .status-on{background:#e4f6eb;color:#167344}
    .status-off{background:#fff0dc;color:#98600b}
    .edit-link{color:#94650d;font-weight:bold;text-decoration:none}
    .delete-btn{border:0;background:#ffe8e8;color:#b42323;
    padding:8px 10px;border-radius:6px;font-weight:bold}
    .empty-state{text-align:center;padding:35px 10px;color:#7b8491}
    .empty-state h3{color:#152238}
    @media(max-width:750px){
      .stats{grid-template-columns:repeat(2,1fr)}
      .admin-top h1{font-size:25px}
    }
    @media(max-width:380px){
      .stats{grid-template-columns:1fr}
    }
    </style>

    <main class="container admin-page">

      <div class="admin-top">
        <div>
          <h1>Dashboard</h1>
          <p>Welcome back, {{ session_admin }}. Manage your restaurant.</p>
        </div>

        <div class="admin-actions">
          <a class="primary-action"
             href="{{ url_for('add_product') }}">+ Add Product</a>

          <a class="secondary-action"
             href="{{ url_for('home') }}">View Website ↗</a>

          <a class="secondary-action"
             href="{{ url_for('restaurant_settings') }}">Settings</a>

          <a class="secondary-action"
             href="{{ url_for('logout') }}">Logout</a>
        </div>
      </div>

      <div class="stats">

        <div class="stat">
          <small>TOTAL PRODUCTS</small>
          <h2>{{ total_products }}</h2>
          <div class="stat-label">Menu items</div>
        </div>

        <div class="stat">
          <small>AVAILABLE</small>
          <h2>{{ available_products }}</h2>
          <div class="stat-label">Visible on website</div>
        </div>

        <div class="stat">
          <small>UNAVAILABLE</small>
          <h2>{{ unavailable_products }}</h2>
          <div class="stat-label">Hidden menu items</div>
        </div>

        <div class="stat">
          <small>CATEGORIES</small>
          <h2>{{ total_categories }}</h2>
          <div class="stat-label">Menu categories</div>
        </div>

      </div>

      <section class="menu-panel">

        <div class="menu-heading">
          <h2>Menu Management</h2>
          <span>{{ total_products }} products registered</span>
        </div>

        {% if products %}
        <div class="table-wrap">
          <table class="admin-table">
            <tr>
              <th>Product</th>
              <th>Category</th>
              <th>Price</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>

            {% for p in products %}
            <tr>
              <td><strong>{{ p.name }}</strong></td>
              <td>{{ p.category }}</td>
              <td>RWF {{ "{:,}".format(p.price) }}</td>

              <td>
                {% if p.available %}
                  <span class="status status-on">Available</span>
                {% else %}
                  <span class="status status-off">Unavailable</span>
                {% endif %}
              </td>

              <td>
                <a class="edit-link"
                   href="{{ url_for('edit_product', product_id=p.id) }}">
                   Edit
                </a>

                &nbsp; | &nbsp;

                <form method="POST"
                      action="{{ url_for('toggle_product', product_id=p.id) }}"
                      style="display:inline">
                  <button type="submit">
                    {{ 'Hide' if p.available else 'Restore' }}
                  </button>
                </form>

                &nbsp; | &nbsp;

                <form method="POST"
                      action="{{ url_for('toggle_product', product_id=p.id) }}"
                      style="display:inline">
                  <button type="submit">
                    {{ 'Hide' if p.available else 'Restore' }}
                  </button>
                </form>

                &nbsp; | &nbsp;

                <form method="POST"
                      action="{{ url_for('delete_product', product_id=p.id) }}"
                      style="display:inline"
                      onsubmit="return confirm('Are you sure you want to delete this product?')">
                  <button class="delete-btn" type="submit">Delete</button>
                </form>
              </td>
            </tr>
            {% endfor %}
          </table>
        </div>

        {% else %}
          <div class="empty-state">
            <h3>Your menu is empty</h3>
            <p>Add your first restaurant product to get started.</p>
            <a class="gold-btn" href="{{ url_for('add_product') }}">
              Add First Product
            </a>
          </div>
        {% endif %}

      </section>

    </main>
    """,
    products=products,
    session_admin=session["admin"],
    total_products=total_products,
    available_products=available_products,
    unavailable_products=unavailable_products,
    total_categories=total_categories
    )

    return render_page(content, "MENUORA Admin Dashboard")

@app.route("/admin/add", methods=["GET", "POST"])
@admin_required
def add_product():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()

        try:
            price = int(request.form.get("price", "0"))
            if not name or not category or price <= 0:
                raise ValueError
        except ValueError:
            flash("Enter a valid name, category and price.")
            return redirect(url_for("add_product"))

        db = get_db()
        db.execute("""
            INSERT INTO products(name,category,description,price,image)
            VALUES(?,?,?,?,?)
        """, (name, category, description, price, image))
        db.commit()
        db.close()
        return redirect(url_for("dashboard"))

    return product_form()

@app.route("/admin/edit/<int:product_id>", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):
    db = get_db()
    product = db.execute(
        "SELECT * FROM products WHERE id=?", (product_id,)
    ).fetchone()

    if not product:
        db.close()
        return "Product not found", 404

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()

        try:
            price = int(request.form.get("price", "0"))
            if not name or not category or price <= 0:
                raise ValueError
        except ValueError:
            db.close()
            return "Please enter valid product details.", 400

        db.execute("""
            UPDATE products
            SET name=?,category=?,description=?,price=?,image=?
            WHERE id=?
        """, (name, category, description, price, image, product_id))
        db.commit()
        db.close()
        return redirect(url_for("dashboard"))

    db.close()
    return product_form(product)

def product_form(product=None):
    content = render_template_string("""
    <div class="panel">
      <h2>{{ heading }}</h2>
      <form method="POST">
        <label>Product name</label>
        <input name="name" value="{{ p.name if p else '' }}" required>

        <label>Category</label>
        <select name="category">
          {% for c in ['Food','Drinks','Desserts','Breakfast','Other'] %}
            <option value="{{ c }}"
              {% if p and p.category == c %}selected{% endif %}>
              {{ c }}
            </option>
          {% endfor %}
        </select>

        <label>Description</label>
        <textarea name="description">{{ p.description if p else '' }}</textarea>

        <label>Price in RWF</label>
        <input type="number" name="price" min="1"
               value="{{ p.price if p else '' }}" required>

        <label>Image URL</label>
        <input type="url" name="image"
               value="{{ p.image if p else '' }}">

        <button class="submit">Save Product</button>
      </form>
      <a class="back" href="{{ url_for('dashboard') }}">← Dashboard</a>
    </div>
    """, p=product, heading="Edit Product" if product else "Add Product")

    return render_page(content, "Product Management")



@app.route("/admin/toggle/<int:product_id>", methods=["POST"])
@admin_required
def toggle_product(product_id):
    db = get_db()

    db.execute("""
        UPDATE products
        SET available = CASE
            WHEN available = 1 THEN 0
            ELSE 1
        END
        WHERE id = ?
    """, (product_id,))

    db.commit()
    db.close()

    return redirect(url_for("dashboard"))



@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def restaurant_settings():
    db = get_db()

    if request.method == "POST":
        name = request.form.get("restaurant_name", "").strip()
        whatsapp = request.form.get("whatsapp", "").strip()
        tagline = request.form.get("tagline", "").strip()

        if not name or not whatsapp.isdigit() or len(whatsapp) < 10:
            flash("Enter a restaurant name and a valid WhatsApp number.")
        else:
            values = {
                "restaurant_name": name,
                "whatsapp": whatsapp,
                "tagline": tagline
            }

            for key, value in values.items():
                db.execute(
                    "INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",
                    (key, value)
                )

            db.commit()
            flash("Restaurant settings saved successfully.")

    saved = {
        row["key"]: row["value"]
        for row in db.execute("SELECT key,value FROM settings").fetchall()
    }
    db.close()

    content = render_template_string("""
    <main class="container section">
      <div class="panel">
        <h2>Restaurant Settings</h2>
        <p>Customize your restaurant information.</p>

        {% with messages = get_flashed_messages() %}
          {% for message in messages %}
            <div class="flash">{{ message }}</div>
          {% endfor %}
        {% endwith %}

        <form method="POST">
          <label>Restaurant Name</label>
          <input name="restaurant_name"
                 value="{{ saved.get('restaurant_name', restaurant_default) }}"
                 required>

          <label>WhatsApp Number</label>
          <input name="whatsapp"
                 type="tel"
                 value="{{ saved.get('whatsapp', whatsapp_default) }}"
                 required>

          <label>Restaurant Tagline</label>
          <textarea name="tagline">{{ saved.get('tagline', 'Fresh food. Beautiful moments.') }}</textarea>

          <button class="submit">Save Settings</button>
        </form>

        <a class="back" href="{{ url_for('dashboard') }}">← Back to Dashboard</a>
      </div>
    </main>
    """,
    saved=saved,
    restaurant_default=RESTAURANT_NAME,
    whatsapp_default=WHATSAPP_NUMBER)

    return render_page(content, "Restaurant Settings")

@app.route("/admin/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (product_id,))
    db.commit()
    db.close()
    return redirect(url_for("dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    print("MENUORA IS READY")
    print("Website: http://127.0.0.1:5000")
    print("Admin login: http://127.0.0.1:5000/login")
    app.run(host="127.0.0.1", port=5000, debug=False)
