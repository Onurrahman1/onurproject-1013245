# Job Application Tracker

A Flask and SQLite app for tracking job applications. Each user can register, log in, add, edit, search and delete their own applications, view a status board, and see status counts and recent changes.

## Setup and run

Use Python 3.10 or newer. In a terminal opened in this folder:

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000 in a browser. On macOS or Linux, activate with source .venv/bin/activate instead. The first run creates database.db and its tables automatically. Register an account, then log in. Stop the server with Ctrl+C. Set the SECRET_KEY environment variable to a long random value to keep sessions valid across restarts; without it, a new key is generated at each start. DATABASE_PATH can optionally point to another SQLite file.

## Structure

- app.py: routes, sessions, database access and CSRF checks.
- helpers.py: login protection, validation, linear search and insertion sort by most recent date.
- schema.sql: users, applications and status_updates. Foreign keys connect users to applications and applications to their status history; deleting an application removes its history.
- templates/: Jinja pages. static/: CSS and JavaScript for responsive layout, live filtering and delete confirmation.
- tests.py: integration tests using an isolated temporary database; test_validation.py and test_search.py: helper edge cases.

Queries use parameters for user input. Statistics uses GROUP BY for counts and a JOIN for history. Passwords are hashed using Werkzeug. Records are scoped to the logged-in user. The dashboard server search scans company and title; the browser also filters already displayed cards as you type.

## Testing

After installing dependencies, run:

    python -m unittest discover -v

For a manual check: register and log in; add applications with different dates and statuses; search by company and title; edit a status; verify the board and statistics; delete an application; log out and check that protected pages redirect. Try invalid fields and a second account to check isolation. This is a local development app, not a production deployment.

## Demonstration Video

[Watch the project demonstration] (https://youtu.be/mBRoHbrQc5A)

