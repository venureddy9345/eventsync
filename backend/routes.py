from datetime import datetime
import base64
import csv
import io

import qrcode
from flask import Blueprint, flash, redirect, render_template, request, url_for, abort, Response
from flask_login import current_user, login_required, login_user, logout_user
from .models import db, Event, Registration, Role, User

main = Blueprint("main", __name__)

def ensure_admin():
    if not current_user.is_authenticated or not current_user.is_admin:
        abort(403)


def build_registration_qr_data(registration):
    return f"{registration.id}:{registration.user_id}:{registration.event_id}"


def render_qr_data_uri(data):
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="white", back_color="black")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"


@main.route("/")
def home():
    category = request.args.get("category")
    events = Event.query.filter_by(published=True)
    if category:
        events = events.filter_by(category=category)
    events = events.order_by(Event.start_datetime.asc()).all()
    return render_template("home.html", events=events, category=category)

@main.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        full_name = request.form["full_name"].strip()
        role_name = request.form.get("role", "student")

        role = Role.query.filter_by(name=role_name).first()
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return redirect(url_for("main.signup"))

        user = User(email=email, full_name=full_name, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Account created successfully.", "success")
        return redirect(url_for("main.home"))

    return render_template("signup.html")

@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Welcome back!", "success")
            return redirect(url_for("main.home"))

        flash("Invalid login credentials.", "danger")
        return redirect(url_for("main.login"))

    return render_template("login.html")

@main.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))

@main.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin:
        total_events = Event.query.count()
        total_signups = Registration.query.filter_by(cancelled=False).count()
        recent_events = Event.query.order_by(Event.start_datetime.desc()).limit(5).all()
        return render_template(
            "dashboard_admin.html",
            total_events=total_events,
            total_signups=total_signups,
            recent_events=recent_events,
        )

    upcoming_registrations = [r for r in current_user.registrations if not r.cancelled and r.event.start_datetime >= datetime.utcnow()]
    return render_template(
        "dashboard_student.html",
        registrations=upcoming_registrations,
    )

@main.route("/dashboard/admin/events")
@login_required
def dashboard_admin_events():
    ensure_admin()
    events = Event.query.order_by(Event.start_datetime.asc()).all()
    return render_template("admin_event_list.html", events=events)

@main.route("/calendar")
def calendar():
    events = Event.query.filter_by(published=True).order_by(Event.start_datetime.asc()).all()
    return render_template("calendar.html", events=events)

@main.route("/event/new", methods=["GET", "POST"])
@login_required
def event_new():
    if not current_user.is_admin:
        flash("Organizer access required.", "danger")
        return redirect(url_for("main.home"))

    if request.method == "POST":
        event = Event(
            title=request.form["title"].strip(),
            description=request.form["description"].strip(),
            category=request.form["category"].strip(),
            start_datetime=datetime.fromisoformat(request.form["start_datetime"]),
            end_datetime=datetime.fromisoformat(request.form["end_datetime"]),
            location=request.form["location"].strip(),
            capacity=int(request.form["capacity"]),
            poster_url=request.form.get("poster_url"),
            published="published" in request.form,
            created_by=current_user,
        )
        db.session.add(event)
        db.session.commit()
        flash("Event created successfully.", "success")
        return redirect(url_for("main.dashboard_admin_events"))

    return render_template("event_form.html", event=None)

@main.route("/event/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def event_edit(event_id):
    ensure_admin()
    event = Event.query.get_or_404(event_id)
    if request.method == "POST":
        event.title = request.form["title"].strip()
        event.description = request.form["description"].strip()
        event.category = request.form["category"].strip()
        event.start_datetime = datetime.fromisoformat(request.form["start_datetime"])
        event.end_datetime = datetime.fromisoformat(request.form["end_datetime"])
        event.location = request.form["location"].strip()
        event.capacity = int(request.form["capacity"])
        event.poster_url = request.form.get("poster_url")
        event.published = "published" in request.form
        db.session.commit()
        flash("Event updated successfully.", "success")
        return redirect(url_for("main.dashboard_admin_events"))

    return render_template("event_form.html", event=event)

@main.route("/event/<int:event_id>/delete", methods=["POST"])
@login_required
def event_delete(event_id):
    ensure_admin()
    event = Event.query.get_or_404(event_id)
    db.session.delete(event)
    db.session.commit()
    flash("Event deleted successfully.", "info")
    return redirect(url_for("main.dashboard_admin_events"))

@main.route("/event/<int:event_id>/attendees/export")
@login_required
def event_attendee_export(event_id):
    ensure_admin()
    event = Event.query.get_or_404(event_id)
    registrations = (
        Registration.query
        .filter_by(event_id=event.id, cancelled=False)
        .join(User)
        .order_by(User.full_name.asc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Student Name", "Email", "Registered At", "Attended"])
    for registration in registrations:
        writer.writerow([
            registration.user.full_name,
            registration.user.email,
            registration.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "Yes" if registration.attended else "No",
        ])

    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename=event_{event.id}_attendees.csv"
    return response

@main.route("/event/<int:event_id>/attendees/validate", methods=["GET", "POST"])
@login_required
def attendee_validate(event_id):
    ensure_admin()
    event = Event.query.get_or_404(event_id)
    validation_message = None

    if request.method == "POST":
        qr_code = request.form.get("qr_code", "").strip()
        if not qr_code:
            flash("Please enter the QR code text.", "warning")
            return redirect(url_for("main.attendee_validate", event_id=event_id))

        parts = qr_code.split(":")
        if len(parts) != 3:
            flash("Invalid QR code format.", "danger")
            return redirect(url_for("main.attendee_validate", event_id=event_id))

        try:
            registration_id = int(parts[0])
            user_id = int(parts[1])
            event_id_token = int(parts[2])
        except ValueError:
            flash("Invalid QR token values.", "danger")
            return redirect(url_for("main.attendee_validate", event_id=event_id))

        if event_id_token != event.id:
            flash("This QR code is not valid for this event.", "danger")
            return redirect(url_for("main.attendee_validate", event_id=event_id))

        registration = Registration.query.filter_by(
            id=registration_id,
            user_id=user_id,
            event_id=event.id,
            cancelled=False,
        ).first()

        if not registration:
            flash("No matching active registration found.", "danger")
            return redirect(url_for("main.attendee_validate", event_id=event_id))

        registration.attended = True
        db.session.commit()
        flash(f"Attendance confirmed for {registration.user.full_name}.", "success")
        return redirect(url_for("main.attendee_validate", event_id=event_id))

    return render_template("validate_attendee.html", event=event)

@main.route("/registration/<int:registration_id>/qr")
@login_required
def registration_qr(registration_id):
    registration = Registration.query.get_or_404(registration_id)
    if not current_user.is_admin and registration.user_id != current_user.id:
        abort(403)

    if registration.cancelled:
        flash("Cannot generate QR for a cancelled registration.", "warning")
        return redirect(url_for("main.dashboard"))

    qr_data = build_registration_qr_data(registration)
    qr_image = render_qr_data_uri(qr_data)
    return render_template("registration_qr.html", registration=registration, qr_image=qr_image)

@main.route("/event/<int:event_id>")
def event_detail(event_id):
    event = Event.query.get_or_404(event_id)
    registration = None
    if current_user.is_authenticated:
        registration = Registration.query.filter_by(user_id=current_user.id, event_id=event.id).first()
    return render_template("event_detail.html", event=event, registration=registration)

@main.route("/event/<int:event_id>/register", methods=["POST"])
@login_required
def event_register(event_id):
    event = Event.query.get_or_404(event_id)
    if event.is_full():
        flash("Event is fully booked.", "danger")
        return redirect(url_for("main.event_detail", event_id=event_id))

    existing = Registration.query.filter_by(user_id=current_user.id, event_id=event.id).first()
    if existing and not existing.cancelled:
        flash("You are already registered for this event.", "warning")
        return redirect(url_for("main.event_detail", event_id=event_id))

    if existing and existing.cancelled:
        existing.cancelled = False
        existing.created_at = datetime.utcnow()
        db.session.commit()
        flash("Registration restored.", "success")
        return redirect(url_for("main.dashboard"))

    registration = Registration(user=current_user, event=event)
    db.session.add(registration)
    db.session.commit()
    flash("Successfully registered for the event.", "success")
    return redirect(url_for("main.dashboard"))

@main.route("/event/<int:event_id>/cancel", methods=["POST"])
@login_required
def event_cancel(event_id):
    registration = Registration.query.filter_by(user_id=current_user.id, event_id=event_id, cancelled=False).first_or_404()
    registration.cancelled = True
    db.session.commit()
    flash("Registration cancelled.", "info")
    return redirect(url_for("main.dashboard"))
