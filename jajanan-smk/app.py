"""
JAJANAN SMK TI PEMBANGUNAN
---------------------------
Website marketplace jajanan sekolah sederhana.
- Siswa/pengunjung bisa lihat daftar jajanan dari berbagai seller (penjual).
- Klik "Pesan via WhatsApp" -> langsung diarahkan ke chat WA seller dengan
  pesan otomatis berisi nama produk yang dipesan.
- Ada halaman admin (login) untuk menambah/mengedit/menghapus seller & produk.

Cara jalanin (lokal, buat testing):
    1. python -m venv venv
    2. source venv/bin/activate      (Windows: venv\\Scripts\\activate)
    3. pip install -r requirements.txt
    4. python app.py
    5. Buka http://127.0.0.1:5000 di browser

Login admin default (WAJIB DIGANTI sebelum di-deploy publik):
    Username : admin
    Password : admin123
    -> ganti di bagian ADMIN_USERNAME / ADMIN_PASSWORD_HASH di bawah,
       atau lewat environment variable ADMIN_USERNAME / ADMIN_PASSWORD.
"""

import os
import sqlite3
from functools import wraps
from urllib.parse import quote

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "jajanan.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "ganti-secret-key-ini-sebelum-deploy")
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024  # 4MB max upload

# ---------- Kredensial admin (ganti sebelum deploy publik!) ----------
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD_HASH = os.environ.get(
    "ADMIN_PASSWORD_HASH",
    generate_password_hash(os.environ.get("ADMIN_PASSWORD", "admin123"))
)


# ============================================================
#  DATABASE
# ============================================================
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    first_time = not os.path.exists(DB_PATH)
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS sellers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_name TEXT,
            whatsapp TEXT NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            description TEXT,
            image_file TEXT,
            available INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (seller_id) REFERENCES sellers(id) ON DELETE CASCADE
        );
        """
    )
    db.commit()

    if first_time:
        # data contoh biar website gak kosong pas pertama kali dijalankan
        db.execute(
            "INSERT INTO sellers (name, class_name, whatsapp, description) VALUES (?,?,?,?)",
            ("Warung Bu Sari", "XI TKJ 1", "6281234567890",
             "Jajanan basah & gorengan, siap ambil di kantin depan.")
        )
        seller_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        sample_products = [
            (seller_id, "Risoles Mayo", 5000, "Isi ayam suwir + mayo, digoreng fresh.", None, 1),
            (seller_id, "Es Teh Manis", 3000, "Seger buat siang-siang bolong.", None, 1),
        ]
        db.executemany(
            "INSERT INTO products (seller_id, name, price, description, image_file, available) "
            "VALUES (?,?,?,?,?,?)",
            sample_products
        )
        db.commit()
    db.close()


# ============================================================
#  HELPERS
# ============================================================
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Silakan login dulu.", "error")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT


def whatsapp_link(number, message):
    number = "".join(ch for ch in number if ch.isdigit())
    if number.startswith("0"):
        number = "62" + number[1:]
    return f"https://wa.me/{number}?text={quote(message)}"


app.jinja_env.filters["rupiah"] = lambda v: f"Rp{v:,.0f}".replace(",", ".")


# ============================================================
#  ROUTES — HALAMAN PUBLIK
# ============================================================
@app.route("/")
def index():
    db = get_db()
    q = request.args.get("q", "").strip()
    if q:
        products = db.execute(
            """SELECT products.*, sellers.name AS seller_name, sellers.whatsapp,
                      sellers.class_name
               FROM products JOIN sellers ON products.seller_id = sellers.id
               WHERE products.available = 1 AND products.name LIKE ?
               ORDER BY products.id DESC""",
            (f"%{q}%",)
        ).fetchall()
    else:
        products = db.execute(
            """SELECT products.*, sellers.name AS seller_name, sellers.whatsapp,
                      sellers.class_name
               FROM products JOIN sellers ON products.seller_id = sellers.id
               WHERE products.available = 1
               ORDER BY products.id DESC"""
        ).fetchall()

    orders = []
    for p in products:
        msg = f"Halo kak {p['seller_name']}, saya mau pesan \"{p['name']}\" lewat website Jajanan SMK. Masih ada kak?"
        orders.append(whatsapp_link(p["whatsapp"], msg))

    return render_template("index.html", products=products, orders=orders, q=q)


@app.route("/seller/<int:seller_id>")
def seller_page(seller_id):
    db = get_db()
    seller = db.execute("SELECT * FROM sellers WHERE id=?", (seller_id,)).fetchone()
    if not seller:
        flash("Seller tidak ditemukan.", "error")
        return redirect(url_for("index"))
    products = db.execute(
        "SELECT * FROM products WHERE seller_id=? AND available=1 ORDER BY id DESC",
        (seller_id,)
    ).fetchall()
    orders = []
    for p in products:
        msg = f"Halo kak {seller['name']}, saya mau pesan \"{p['name']}\" lewat website Jajanan SMK. Masih ada kak?"
        orders.append(whatsapp_link(seller["whatsapp"], msg))
    return render_template("seller.html", seller=seller, products=products, orders=orders)


# ============================================================
#  ROUTES — ADMIN AUTH
# ============================================================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["is_admin"] = True
            flash("Login berhasil.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Username atau password salah.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("Sudah logout.", "success")
    return redirect(url_for("index"))


# ============================================================
#  ROUTES — ADMIN DASHBOARD (kelola seller & produk)
# ============================================================
@app.route("/admin")
@login_required
def admin_dashboard():
    db = get_db()
    sellers = db.execute("SELECT * FROM sellers ORDER BY id DESC").fetchall()
    products = db.execute(
        """SELECT products.*, sellers.name AS seller_name
           FROM products JOIN sellers ON products.seller_id = sellers.id
           ORDER BY products.id DESC"""
    ).fetchall()
    return render_template("admin_dashboard.html", sellers=sellers, products=products)


@app.route("/admin/seller/add", methods=["POST"])
@login_required
def add_seller():
    db = get_db()
    name = request.form.get("name", "").strip()
    class_name = request.form.get("class_name", "").strip()
    whatsapp = request.form.get("whatsapp", "").strip()
    description = request.form.get("description", "").strip()
    if not name or not whatsapp:
        flash("Nama seller & nomor WhatsApp wajib diisi.", "error")
        return redirect(url_for("admin_dashboard"))
    db.execute(
        "INSERT INTO sellers (name, class_name, whatsapp, description) VALUES (?,?,?,?)",
        (name, class_name, whatsapp, description)
    )
    db.commit()
    flash(f"Seller '{name}' ditambahkan.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/seller/<int:seller_id>/delete", methods=["POST"])
@login_required
def delete_seller(seller_id):
    db = get_db()
    db.execute("DELETE FROM sellers WHERE id=?", (seller_id,))
    db.commit()
    flash("Seller & produknya dihapus.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/product/add", methods=["POST"])
@login_required
def add_product():
    db = get_db()
    seller_id = request.form.get("seller_id")
    name = request.form.get("name", "").strip()
    price = request.form.get("price", "0")
    description = request.form.get("description", "").strip()

    if not seller_id or not name:
        flash("Seller & nama produk wajib diisi.", "error")
        return redirect(url_for("admin_dashboard"))

    try:
        price = int(price)
    except ValueError:
        price = 0

    image_filename = None
    file = request.files.get("image")
    if file and file.filename and allowed_file(file.filename):
        image_filename = secure_filename(f"{name}_{file.filename}".replace(" ", "_"))
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], image_filename))

    db.execute(
        "INSERT INTO products (seller_id, name, price, description, image_file, available) "
        "VALUES (?,?,?,?,?,1)",
        (seller_id, name, price, description, image_filename)
    )
    db.commit()
    flash(f"Produk '{name}' ditambahkan.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/product/<int:product_id>/toggle", methods=["POST"])
@login_required
def toggle_product(product_id):
    db = get_db()
    row = db.execute("SELECT available FROM products WHERE id=?", (product_id,)).fetchone()
    if row:
        new_val = 0 if row["available"] else 1
        db.execute("UPDATE products SET available=? WHERE id=?", (new_val, product_id))
        db.commit()
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/product/<int:product_id>/delete", methods=["POST"])
@login_required
def delete_product(product_id):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (product_id,))
    db.commit()
    flash("Produk dihapus.", "success")
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
