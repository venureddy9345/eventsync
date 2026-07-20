# Event Horizon

Event Horizon is a centralized college event management web application built with Python and Flask. It provides Admin/Organizer and Student workflows for event creation, discovery, registration, and dashboard reporting.

## Proposed Project Structure

- `backend/`
  - `app.py` - Flask application factory and entrypoint
  - `config.py` - environment-aware configuration
  - `models.py` - SQLAlchemy ORM models for Users, Roles, Events, Registrations
  - `routes.py` - controller routes for authentication, event management, and registration
  - `templates/` - Jinja2 templates for pages and dashboards
  - `static/`
    - `css/styles.css` - starter front-end styling
    - `js/main.js` - starter JavaScript for UI enhancements
- `requirements.txt` - Python dependencies

## Database Schema

### Users
- `id`: integer primary key
- `email`: unique string
- `password_hash`: hashed password
- `full_name`: string
- `role_id`: foreign key to Roles

### Roles
- `id`: integer primary key
- `name`: unique role name (`admin`, `student`)
- `description`: optional description

### Events
- `id`: integer primary key
- `title`, `description`, `category`
- `start_datetime`, `end_datetime`
- `location`
- `capacity`
- `poster_url`
- `published`: boolean
- `created_by_id`: foreign key to Users

### Registrations
- `id`: integer primary key
- `user_id`: foreign key to Users
- `event_id`: foreign key to Events
- `created_at`: timestamp
- `cancelled`: boolean
- unique constraint on `(user_id, event_id)` to prevent duplicate signups

## Setup Guide

1. Create and activate a Python virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure environment variables as needed:
   - `SECRET_KEY` for Flask session security
   - `DATABASE_URL` for PostgreSQL or SQLite

4. Start the application:
   ```powershell
   python run.py
   ```

5. Open in your browser:
   ```text
   http://127.0.0.1:5000/
   ```

6. Demo users are seeded automatically on first startup:
- Admin: `admin@eventsync.app` / `Admin123!`
  - Student: `student@eventsync.app` / `Student123!`

## Core Routes and Templates

- `/` - Event discovery and filtering
- `/signup` - Student or Admin sign up
- `/login` - User login
- `/logout` - Logout
- `/dashboard/student` - Student events dashboard
- `/dashboard/admin` - Admin event summary and attendee stats
- `/event/new` - Create event (Admin only)
- `/event/<id>` - Event details
- `/event/<id>/register` - Register for event
- `/event/<id>/cancel` - Cancel registration

## Next Steps

- Add role-based registration logic for organizer-only access
- Extend template layouts with a calendar widget and event cards
- Add file upload support for poster images
- Add CSV export for attendee lists in the Admin dashboard
