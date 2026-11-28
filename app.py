import os, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-before-production")
uri = os.environ.get("DATABASE_URL", "sqlite:///topup.db")
if uri.startswith("postgres://"): uri = uri.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = uri
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_code = db.Column(db.String(24), unique=True, nullable=False)
    product = db.Column(db.String(40), nullable=False)
    package = db.Column(db.String(100), nullable=False)
    player_id = db.Column(db.String(40), nullable=False)
    player_name = db.Column(db.String(80), default="")
    contact = db.Column(db.String(80), nullable=False)
    payment_reference = db.Column(db.String(100), default="")
    delivery_reference = db.Column(db.String(100), default="")
    status = db.Column(db.String(24), default="Pending", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def admin_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not session.get("admin_id"): return redirect(url_for("login"))
        return fn(*a, **kw)
    return wrapped

@app.get("/")
def home(): return render_template("home.html")

@app.route("/order", methods=["GET","POST"])
def order():
    if request.method == "POST":
        product = request.form.get("product","").strip()
        package = request.form.get("package","").strip()
        pid = request.form.get("player_id","").strip()
        contact = request.form.get("contact","").strip()
        if product not in ("Diamond Top-Up","Like Top-Up","Glory Support") or not all((package,pid,contact)):
            flash("সব তথ্য সঠিকভাবে পূরণ করুন।"); return redirect(url_for("order"))
        code = "SOJ" + secrets.token_hex(4).upper()
        obj = Order(order_code=code, product=product, package=package[:100], player_id=pid[:40],
                    player_name=request.form.get("player_name","")[:80], contact=contact[:80])
        db.session.add(obj); db.session.commit()
        return render_template("created.html", order=obj)
    return render_template("order.html")

@app.route("/track", methods=["GET","POST"])
def track():
    found = None
    if request.method == "POST":
        code = request.form.get("code","").strip().upper()
        found = Order.query.filter_by(order_code=code).first()
        if not found: flash("এই Order ID পাওয়া যায়নি।")
    return render_template("track.html", order=found)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user=Admin.query.filter_by(username=request.form.get("username","").strip()).first()
        if user and check_password_hash(user.password_hash,request.form.get("password","")):
            session["admin_id"]=user.id; return redirect(url_for("admin"))
        flash("লগইন তথ্য সঠিক নয়।")
    return render_template("login.html")

@app.get("/logout")
def logout(): session.clear(); return redirect(url_for("home"))

@app.get("/admin")
@admin_required
def admin(): return render_template("admin.html", orders=Order.query.order_by(Order.created_at.desc()).limit(200).all())

@app.post("/admin/order/<int:oid>")
@admin_required
def update_order(oid):
    obj=db.session.get(Order,oid)
    if not obj: abort(404)
    status=request.form.get("status","")
    if status not in ("Pending","Payment Verified","Processing","Delivered","Rejected"): abort(400)
    delivery_ref=request.form.get("delivery_reference","").strip()[:100]
    if status == "Delivered" and not delivery_ref:
        flash("Delivered করতে Supplier-এর delivery transaction/reference ID দিতে হবে।")
        return redirect(url_for("admin"))
    obj.status=status
    obj.payment_reference=request.form.get("payment_reference","").strip()[:100]
    obj.delivery_reference=delivery_ref
    db.session.commit()
    return redirect(url_for("admin"))

@app.cli.command("create-admin")
def create_admin():
    username=os.environ.get("ADMIN_USERNAME","")
    password=os.environ.get("ADMIN_PASSWORD","")
    if not username or len(password)<12: raise SystemExit("Set ADMIN_USERNAME and ADMIN_PASSWORD (12+ chars).")
    with app.app_context():
        db.create_all()
        if not Admin.query.filter_by(username=username).first():
            db.session.add(Admin(username=username,password_hash=generate_password_hash(password))); db.session.commit()
    print("Admin ready")

with app.app_context():
    db.create_all()
    # Add the new delivery-reference column to existing databases safely.
    if "delivery_reference" not in {c["name"] for c in inspect(db.engine).get_columns("order")}:
        with db.engine.begin() as conn:
            conn.execute(text("ALTER TABLE \"order\" ADD COLUMN delivery_reference VARCHAR(100) DEFAULT ''"))
if __name__ == "__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
