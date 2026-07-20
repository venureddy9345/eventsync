import os
from datetime import datetime, timedelta
from sqlalchemy import inspect, text
from flask import Flask
from flask_login import LoginManager
from .config import Config
from .models import db, Role, User, Event
from .routes import main


def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)

    db.init_app(app)

    login_manager = LoginManager(app)
    login_manager.login_view = "main.login"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    app.register_blueprint(main)

    with app.app_context():
        db.create_all()
        _ensure_database_schema()
        _create_default_roles()
        _seed_default_users_and_events()

    return app


def _ensure_database_schema():
    inspector = inspect(db.engine)
    if "registrations" in inspector.get_table_names():
        existing_columns = [column["name"] for column in inspector.get_columns("registrations")]
        if "attended" not in existing_columns:
            with db.engine.begin() as conn:
                conn.execute(text("ALTER TABLE registrations ADD COLUMN attended BOOLEAN DEFAULT 0 NOT NULL"))


def _create_default_roles():
    if Role.query.filter_by(name="admin").first() is None:
        admin_role = Role(name="admin", description="Platform administrator / event organizer")
        student_role = Role(name="student", description="College student user")
        db.session.add_all([admin_role, student_role])
        db.session.commit()


def _seed_default_users_and_events():
    admin_role = Role.query.filter_by(name="admin").first()
    student_role = Role.query.filter_by(name="student").first()

    admin_user = User.query.filter_by(email="admin@eventsync.app").first()
    if admin_user is None:
        admin_user = User(
            email="admin@eventsync.app",
            full_name="EventSync Admin",
            role=admin_role,
        )
        admin_user.set_password("Admin123!")
        db.session.add(admin_user)

    student_user = User.query.filter_by(email="student@eventsync.app").first()
    if student_user is None:
        student_user = User(
            email="student@eventsync.app",
            full_name="Demo Student",
            role=student_role,
        )
        student_user.set_password("Student123!")
        db.session.add(student_user)

    db.session.commit()

    if Event.query.count() == 0:
        demo_events = [
            Event(
                title="Campus Hackathon Kickoff",
                description="Rapid collaboration and creativity: build your project, pitch your idea, and win prizes.",
                category="Tech",
                start_datetime=datetime.utcnow() + timedelta(days=3, hours=18),
                end_datetime=datetime.utcnow() + timedelta(days=3, hours=22),
                location="Innovation Lab",
                capacity=80,
                poster_url="https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&fit=crop&w=1200&q=80",
                published=True,
                created_by=admin_user,
            ),
            Event(
                title="Wellness Workshop: Mindful Study Habits",
                description="Learn effective planning, stress reduction, and study routines to stay energized through the semester.",
                category="Wellness",
                start_datetime=datetime.utcnow() + timedelta(days=5, hours=16),
                end_datetime=datetime.utcnow() + timedelta(days=5, hours=18),
                location="Student Center Room 204",
                capacity=50,
                poster_url="https://images.unsplash.com/photo-1515378791036-0648a3ef77b2?auto=format&fit=crop&w=1200&q=80",
                published=True,
                created_by=admin_user,
            ),
            Event(
                title="Career Fair Prep Session",
                description="Get one-on-one resume tips, interview coaching, and employer insights before the campus fair.",
                category="Career",
                start_datetime=datetime.utcnow() + timedelta(days=7, hours=13),
                end_datetime=datetime.utcnow() + timedelta(days=7, hours=15),
                location="Business Atrium",
                capacity=120,
                poster_url="https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?auto=format&fit=crop&w=1200&q=80",
                published=True,
                created_by=admin_user,
            ),
        ]
        db.session.add_all(demo_events)
        db.session.commit()


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
