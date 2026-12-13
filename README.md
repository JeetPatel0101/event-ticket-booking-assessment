# Admit One - Event Ticket Booking

## Project overview

Admit One is a full-stack event ticket booking application for discovering events, booking tickets, and managing bookings. It supports user registration and login, role-based admin access, event discovery and filtering, transactional ticket bookings, booking cancellation, ticket PDFs with QR codes, and venue links.

The backend is built with Python, FastAPI, SQLite, PyJWT, and bcrypt. The frontend is built with React, Vite, React Router, and Tailwind CSS. The backend exposes documented REST API endpoints and uses SQLite transactions to keep ticket availability consistent when bookings are created or cancelled.

### Main features

- Register and log in with JWT-based authentication.
- Search and filter concerts, conferences, sports, and theatre events.
- Book tickets and cancel eligible bookings.
- View booking history and download ticket PDFs containing unique QR codes.
- Use optional Google Maps links for event venues.
- Manage events, seats, users, analytics, and ticket verification from the admin workspace.
- Store and retrieve data with a local SQLite database.

## Requirements

- Python 3.10 or newer
- Node.js 20.19 or newer, or Node.js 22.12 or newer
- npm

The commands below assume the project is at:

```text
D:\event-ticket-booking\event-ticket-booking
```

## First-time setup

Open Command Prompt and run these commands one at a time:

```cmd
cd /d D:\event-ticket-booking\event-ticket-booking
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r backend\requirements.txt
cd frontend
npm install
cd ..
```

## Run the project

Open **two Command Prompt windows**.

### Terminal 1: Backend

```cmd
cd /d D:\event-ticket-booking\event-ticket-booking
.venv\Scripts\activate.bat
cd backend
set JWT_SECRET=dev-only-secret-change-me-32-bytes-min
set ADMIN_SECRET=joGHZfKWs34ybrlqoC_imuttIhJkbaVFYejvzVR-UEs
python -m uvicorn app.main:get_app --factory --host 127.0.0.1 --port 4000 --reload
```

Keep this terminal open.

### Terminal 2: Frontend

```cmd
cd /d D:\event-ticket-booking\event-ticket-booking\frontend
if exist node_modules\.vite\lock rmdir /s /q node_modules\.vite\lock
npm run dev
```

Keep this terminal open.

## Open the project

- Frontend: http://localhost:5173
- Backend API docs: http://localhost:4000/api/docs
- Backend health check: http://localhost:4000/api/health

The backend automatically creates the database and sample data on startup.

## Screenshots

### Login

![Login page](docs/screenshots/login.png)

### Event discovery

![Event discovery page](docs/screenshots/events.png)

### Admin workspace

![Admin workspace](docs/screenshots/admin.png)

## Venue, ticket PDF, and QR features

- Admins can add an optional Google Maps link when creating or editing an event.
- Venue names on event cards, booking dialogs, and My Bookings open that map link.
- Confirmed bookings show one unique QR code for each ticket.
- My Bookings can download a PDF containing every ticket and its QR code.
- Admins can scan a ticket QR code or enter its code to verify it.

## Admin login

Open:

http://localhost:5173/admin-access/joGHZfKWs34ybrlqoC_imuttIhJkbaVFYejvzVR-UEs

Use:

- Email: `admin@example.com`
- Password: `Admin@123`

## Stop the project

Press `Ctrl+C` in both terminal windows.

## If a command does not work

- If `python` is not recognized, replace `python` with `py`.
- If `.venv\Scripts\activate.bat` is not found, run `python -m venv .venv` from the project root again.
- If Vite reports a command lock, stop all running Vite terminals and run:

```cmd
cd /d D:\event-ticket-booking\event-ticket-booking\frontend
if exist node_modules\.vite\lock rmdir /s /q node_modules\.vite\lock
npm run dev
```

- If port 4000 is already in use, close the old backend terminal and run the backend command again.

## Test report

The full backend test report, including test results and coverage, is available in [docs/test-report.txt](docs/test-report.txt).

## My AI Usage

### AI tools used

- **GitHub Copilot**: I used GitHub Copilot in VS Code as my primary AI development assistant.
- I did not use any other AI tools for this project.

### How I used AI

- I used GitHub Copilot to understand the existing project structure and explain unfamiliar code.
- I asked it for implementation suggestions when adding or changing application features.
- I used it to help generate and refine unit tests for the backend services and routes.
- I used it to troubleshoot errors, review possible fixes, and identify edge cases.
- I used it to improve project documentation, including this README, while keeping the existing setup and execution instructions intact.

### Reflection on AI's impact

GitHub Copilot made my workflow faster by reducing the time spent on repetitive coding, searching for patterns, and drafting initial solutions. It was especially helpful for brainstorming approaches, producing a starting point for tests, and explaining code that needed investigation.

AI did not replace my own judgment. I reviewed its suggestions, checked them against the project's existing patterns, and validated changes through tests and manual execution. This verification was important because AI-generated output can contain mistakes or miss project-specific requirements. Overall, AI improved my productivity and helped me focus more on design decisions, correctness, and testing.
