import os
import csv
from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request
import validators
import re

app = Flask(__name__)

app.config["TEMPLATES_AUTO_RELOAD"] = True

app.secret_key = os.urandom(24)

db = SQL("sqlite:///manager.db")

def validate_email(email):
    return validators.email(email)

def validate_phone_number(number):
    return bool(re.match(r"^\d{10}$", number))

def validate_date(date):
    return bool(re.match(r"^(0[1-9]|[12][0-9]|3[01])-(0[1-9]|1[0-2])-(\d{4})$", date))


@app.route("/")
def index():
    """Dashboard: View all reminders sorted by priority"""
    reminders = db.execute(
        "SELECT reminders.id, clients.name, reminders.date, reminders.note, reminders.priority "
        "FROM reminders JOIN clients ON reminders.client_id = clients.id "
        "ORDER BY reminders.priority ASC"
    )
    return render_template("index.html", reminders=reminders)


@app.route("/add_client", methods=["GET", "POST"])
def add_client():
    """Add a new client"""
    if request.method == "POST":
        name = request.form.get("name").strip().lower()
        email = request.form.get("email").strip()
        phone = request.form.get("phone").strip()

        if not name or not email or not phone:
            flash("All fields are required!", "danger")
            return redirect("/add_client")

        if not validate_email(email):
            flash("Invalid email format.", "danger")
            return redirect("/add_client")

        if not validate_phone_number(phone):
            flash("Phone number must be exactly 10 digits.", "danger")
            return redirect("/add_client")

        existing_client = db.execute("SELECT * FROM clients WHERE name = ? OR email = ? OR phone = ?", name, email, phone)
        if existing_client:
            flash("Client name, email, or phone already exists.", "danger")
            return redirect("/add_client")

        db.execute("INSERT INTO clients (name, email, phone) VALUES (?, ?, ?)", name, email, phone)
        flash("Client added successfully!", "success")
        return redirect("/")

    return render_template("add_client.html")


@app.route("/add_reminder", methods=["GET", "POST"])
def add_reminder():
    """Add a new reminder for an existing client"""
    if request.method == "POST":
        client_id = request.form.get("client_id")
        date = request.form.get("date")
        note = request.form.get("note").strip()
        priority = request.form.get("priority")

        if not client_id or not date or not note or not priority:
            flash("All fields are required!", "danger")
            return redirect("/add_reminder")

        if not validate_date(date):
            flash("Date must be in DD-MM-YYYY format.", "danger")
            return redirect("/add_reminder")

        if len(note) > 50:
            flash("Note must be 50 characters or less.", "danger")
            return redirect("/add_reminder")

        db.execute("INSERT INTO reminders (client_id, date, note, priority) VALUES (?, ?, ?, ?)",
                   client_id, date, note, int(priority))

        flash("Reminder added successfully!", "success")
        return redirect("/")

    clients = db.execute("SELECT id, name FROM clients ORDER BY name ASC")
    return render_template("add_reminder.html", clients=clients)


@app.route("/search")
def search():
    """Search for clients"""
    q = request.args.get("q", "").strip().lower()

    if q:
        results = db.execute("SELECT * FROM clients WHERE name LIKE ? OR email LIKE ? OR phone LIKE ?",
                             f"%{q}%", f"%{q}%", f"%{q}%")
    else:
        results = []

    return render_template("search.html", results=results, query=q)
