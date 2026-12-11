# Facial Recognition Attendance System

A complete attendance management system that uses face recognition and liveness detection to mark student attendance automatically — no manual roll calls, no proxy attendance.

Built as a Final Year Project (BS Information Technology, Government College University Faisalabad), graded **A (96%)**.

## Features

- **Automatic face-recognition attendance** — students are recognized from the camera and marked present in real time
- **Liveness detection** — checks that a real, live person is in front of the camera, blocking photo/video spoofing
- **Student registration** — capture and train face images for new students through a guided UI
- **Teacher panel (desktop)** — login-protected dashboard to view students, attendance, leaves and percentages
- **Web panel (Flask)** — browser-based dashboard with per-student attendance history, monthly trends, leave management and manual attendance entry
- **Attendance reports** — summary views with attended classes, approved leaves, effective classes and attendance percentage per student
- **Leave management** — add, approve and remove student leaves; approved leaves are excluded from the percentage calculation
- **Secure login** — salted PBKDF2 password hashing, environment-based secrets, and login protection on every panel page

## Tech Stack

| Area | Technology |
| --- | --- |
| Language | Python |
| Face recognition | `face_recognition` (dlib), OpenCV |
| Liveness detection | MediaPipe |
| Desktop UI | Tkinter, Pillow |
| Web panel | Flask |
| Database | SQLite (WAL mode, parameterized queries) |
| Voice feedback | pyttsx3 |

## Project Structure

```text
├── main.py                  # Desktop application entry point
├── app.py                   # Flask web panel
├── templates/               # Flask HTML pages (login, panel, leaves, ...)
├── automaticAttendance.py   # Real-time face-recognition attendance
├── livenessDetection.py     # Anti-spoofing liveness checks
├── registerStudentUI.py     # Student registration UI
├── takeImage.py             # Face image capture
├── TrainImage.py            # Face model training
├── teacher_panel.py         # Desktop teacher dashboard
├── attendanceReport.py      # Attendance reporting
├── studentProfileViewer.py  # Student profile viewer
├── create_db.py             # Database/table creation
└── db_manager.py            # Database connection + password security
```

## Getting Started

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set the first-run admin password

The admin account is created on first run. Set your own password first
(recommended), otherwise a one-time password is generated and printed in
the terminal — save it and change it after logging in.

**Windows (PowerShell):**

```powershell
$env:ATTENDANCE_ADMIN_PASSWORD = "your-strong-password"
$env:FLASK_SECRET_KEY = "a-long-random-secret"
```

**Linux / macOS:**

```bash
export ATTENDANCE_ADMIN_PASSWORD="your-strong-password"
export FLASK_SECRET_KEY="a-long-random-secret"
```

### 3. Run the desktop application

```bash
python main.py
```

### 4. Run the web panel

```bash
python app.py
```

Then open `http://127.0.0.1:5000` in your browser and log in as `admin`.

## Security Notes

- Passwords are stored as salted **PBKDF2-HMAC-SHA256** hashes — never in plain text
- No default or hard-coded passwords; the first admin password comes from an environment variable or is generated once
- Flask secret key is read from the environment, debug mode is off unless explicitly enabled
- Every panel page requires login; session cookies are `HttpOnly` with `SameSite=Lax`
- All SQL queries use parameterized placeholders, preventing SQL injection
- The database, student face images and credentials are excluded from this repository via `.gitignore`

## Local Assets Not Included

For privacy and repository size, the following are **not** part of this repo and are created locally when you run the system:

- `attendance_system.db` — SQLite database (created automatically)
- Student face images / training data
- Trained face encodings (`.pkl`)
- UI images (`UI_Image/`)

## Author

**Muhammad Awais** — Python Developer & AI/ML Engineer, Faisalabad, Pakistan
GitHub: [@Awaisilyas24](https://github.com/Awaisilyas24)
