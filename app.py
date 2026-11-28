import os
import secrets
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this")
database_url = os.environ.get("DATABASE_URL", "sqlite:///sojib_editor.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    category = db.Column(db.String(80), default="Editing")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), default="")
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Admin হিসেবে লগইন করুন।", "error")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.get("/")
def index():
    projects = Project.query.order_by(Project.created_at.desc()).all()
    return render_template("index.html", projects=projects)

@app.post("/contact")
def contact():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    body = request.form.get("message", "").strip()
    if not name or not body:
        flash("নাম ও মেসেজ লিখুন।", "error")
    else:
        db.session.add(Message(name=name[:100], email=email[:160], body=body[:5000]))
        db.session.commit()
        flash("আপনার মেসেজ পাঠানো হয়েছে।", "success")
    return redirect(url_for("index"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip(), is_admin=True).first()
        if user and check_password_hash(user.password_hash, request.form.get("password", "")):
            session["admin_id"] = user.id
            return redirect(url_for("admin"))
        flash("লগইন তথ্য সঠিক নয়।", "error")
    return render_template("auth.html")

@app.route("/setup", methods=["GET", "POST"])
def setup_admin():
    if User.query.filter_by(is_admin=True).first():
        return "Admin setup is already complete.", 403
    setup_token = os.environ.get("ADMIN_SETUP_TOKEN", "")
    if not setup_token:
        return "Admin setup is not configured.", 503
    if request.method == "POST":
        supplied = request.form.get("setup_token", "")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not secrets.compare_digest(supplied, setup_token):
            flash("Setup key সঠিক নয়।", "error")
        elif len(username) < 3 or len(password) < 10:
            flash("Username কমপক্ষে ৩ অক্ষর এবং password কমপক্ষে ১০ অক্ষরের হতে হবে।", "error")
        elif User.query.filter_by(username=username).first():
            flash("এই username আগে থেকেই আছে।", "error")
        else:
            user = User(username=username[:80], password_hash=generate_password_hash(password), is_admin=True)
            db.session.add(user)
            db.session.commit()
            session["admin_id"] = user.id
            return redirect(url_for("admin"))
    return render_template("setup.html")

@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db.session.add(Project(title=title[:160], description=request.form.get("description", "")[:3000], category=request.form.get("category", "Editing")[:80]))
            db.session.commit()
            flash("প্রজেক্ট যোগ হয়েছে।", "success")
        return redirect(url_for("admin"))
    return render_template("admin.html", projects=Project.query.order_by(Project.created_at.desc()).all(), messages=Message.query.order_by(Message.created_at.desc()).all())

@app.post("/admin/delete/<int:project_id>")
@admin_required
def delete_project(project_id):
    project = db.session.get(Project, project_id)
    if project:
        db.session.delete(project)
        db.session.commit()
    return redirect(url_for("admin"))

@app.cli.command("create-admin")
def create_admin():
    username, password = os.environ.get("ADMIN_USERNAME"), os.environ.get("ADMIN_PASSWORD")
    if not username or not password:
        raise SystemExit("Set ADMIN_USERNAME and ADMIN_PASSWORD first.")
    with app.app_context():
        db.create_all()
        if User.query.filter_by(username=username).first():
            print("Admin already exists.")
            return
        db.session.add(User(username=username, password_hash=generate_password_hash(password), is_admin=True))
        db.session.commit()
        print("Admin created.")

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
