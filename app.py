from flask import Flask, render_template, request, redirect, url_for, session
import os
import secrets
from datetime import datetime

from create_db import create_database
from db_manager import db_connection, hash_password, verify_password

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("FLASK_COOKIE_SECURE") == "1",
)

create_database()


# -------------------- Utilities --------------------

def load_credentials():
    with db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT username, password FROM credentials LIMIT 1")
        row = cursor.fetchone()

    if row:
        return row[0], row[1]

    return None, None


def load_students():
    with db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT enrollment, name FROM students ORDER BY name")
        rows = cursor.fetchall()

    return [{"Enrollment_id": r[0], "Name": r[1]} for r in rows]


def require_login():
    return "teacher" not in session


# -------------------- Routes --------------------

@app.route("/")
def home():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():
    user = request.form["username"]
    pwd = request.form["password"]

    stored_user, stored_pass = load_credentials()

    if stored_user and user == stored_user and verify_password(pwd, stored_pass):
        session["teacher"] = user
        return redirect(url_for("panel"))

    return render_template("login.html", error="Invalid credentials!")


@app.route("/panel")
def panel():
    if require_login():
        return redirect(url_for("home"))

    students = load_students()

    with db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(DISTINCT date) FROM attendance")
        total_classes = cursor.fetchone()[0] or 0

        student_stats = []

        for s in students:
            cursor.execute(
                "SELECT COUNT(*) FROM attendance WHERE enrollment = ?",
                (s["Enrollment_id"],)
            )
            attended = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM leaves WHERE enrollment = ? AND approved = 1",
                (s["Enrollment_id"],)
            )
            approved_leaves = cursor.fetchone()[0]

            effective_classes = max(total_classes - approved_leaves, 0)
            pct = round((attended / effective_classes) * 100, 1) if effective_classes else 0

            student_stats.append({
                **s,
                "Attended": attended,
                "Leaves": approved_leaves,
                "Percentage": pct
            })

    low_count = sum(1 for s in student_stats if s["Percentage"] < 75)
    critical_count = sum(1 for s in student_stats if s["Percentage"] < 50)

    return render_template(
        "panel.html",
        students=student_stats,
        total_classes=total_classes,
        low_count=low_count,
        critical_count=critical_count
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/student_attendance/<enrollment_id>")
def student_attendance(enrollment_id):
    if require_login():
        return redirect(url_for("home"))

    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    with db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM students WHERE enrollment = ?", (enrollment_id,))
        student_row = cursor.fetchone()
        student_name = student_row[0] if student_row else enrollment_id

        cursor.execute("SELECT COUNT(DISTINCT date) FROM attendance")
        total_classes = cursor.fetchone()[0] or 0

        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE enrollment = ?",
            (enrollment_id,)
        )
        attended = cursor.fetchone()[0]

        query = "SELECT date, time FROM attendance WHERE enrollment = ?"
        params = [enrollment_id]

        if date_from:
            query += " AND date >= ?"
            params.append(date_from)

        if date_to:
            query += " AND date <= ?"
            params.append(date_to)

        query += " ORDER BY date DESC, time DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        cursor.execute("""
            SELECT strftime('%Y-%m', date), COUNT(*)
            FROM attendance
            WHERE enrollment = ?
            GROUP BY strftime('%Y-%m', date)
            ORDER BY 1
        """, (enrollment_id,))
        trend_rows = cursor.fetchall()

        cursor.execute("""
            SELECT leave_date, reason, approved
            FROM leaves
            WHERE enrollment = ?
            ORDER BY leave_date DESC
        """, (enrollment_id,))
        leave_rows = cursor.fetchall()

        cursor.execute(
            "SELECT COUNT(*) FROM leaves WHERE enrollment = ? AND approved = 1",
            (enrollment_id,)
        )
        approved_leaves = cursor.fetchone()[0]

    effective_classes = max(total_classes - approved_leaves, 0)
    percentage = round((attended / effective_classes) * 100, 2) if effective_classes else 0

    summary = {
        "TotalClasses": total_classes,
        "Attended": attended,
        "Percentage": percentage,
        "Absent": max(effective_classes - attended, 0),
        "Leaves": approved_leaves,
        "EffectiveClasses": effective_classes
    }

    attendance_records = [{"Date": r[0], "Time": r[1]} for r in rows]
    trend_data = [{"month": r[0], "count": r[1]} for r in trend_rows]
    leave_records = [{"Date": r[0], "Reason": r[1] or "—", "Approved": r[2]} for r in leave_rows]

    return render_template(
        "student_attendance.html",
        student=student_name,
        enrollment_id=enrollment_id,
        attendance=attendance_records,
        summary=summary,
        trend_data=trend_data,
        leave_records=leave_records,
        date_from=date_from,
        date_to=date_to
    )


@app.route("/attendance_summary")
def attendance_summary():
    if require_login():
        return redirect(url_for("home"))

    with db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(DISTINCT date) FROM attendance")
        total_classes = cursor.fetchone()[0] or 0

        cursor.execute("SELECT enrollment, name FROM students ORDER BY name")
        students_raw = cursor.fetchall()

        students = []

        for enrollment, name in students_raw:
            cursor.execute(
                "SELECT COUNT(*) FROM attendance WHERE enrollment = ?",
                (enrollment,)
            )
            attended = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM leaves WHERE enrollment = ? AND approved = 1",
                (enrollment,)
            )
            approved_leaves = cursor.fetchone()[0]

            effective_classes = max(total_classes - approved_leaves, 0)
            pct = round((attended / effective_classes) * 100, 2) if effective_classes else 0

            students.append({
                "Enrollment": enrollment,
                "Name": name,
                "Attended": attended,
                "Leaves": approved_leaves,
                "Percentage": pct
            })

    return render_template("attendance_summary.html",
                           students=students,
                           total_classes=total_classes)


@app.route("/manual_attendance", methods=["GET", "POST"])
def manual_attendance():
    if require_login():
        return redirect(url_for("home"))

    students = load_students()
    message = None
    error = None

    if request.method == "POST":

        enrollment = request.form.get("enrollment")
        att_date = request.form.get("att_date")
        att_time = request.form.get("att_time") or datetime.now().strftime("%H:%M:%S")

        if not enrollment or not att_date:
            error = "Please select student and date"

        else:
            with db_connection() as conn:
                cursor = conn.cursor()

                cursor.execute("""
                    SELECT id FROM attendance
                    WHERE enrollment = ? AND date = ?
                """, (enrollment, att_date))

                if cursor.fetchone():
                    error = "Already marked for this date"
                else:
                    cursor.execute("""
                        INSERT INTO attendance (enrollment, name, date, time)
                        VALUES (?, ?, ?, ?)
                    """, (enrollment, "", att_date, att_time))

                    message = "Attendance added successfully!"

    return render_template("manual_attendance.html",
                           students=students,
                           message=message,
                           error=error)


@app.route("/change_password", methods=["GET", "POST"])
def change_password():
    if require_login():
        return redirect(url_for("home"))

    message = None
    error = None

    if request.method == "POST":

        current_pwd = request.form.get("current_password")
        new_pwd = request.form.get("new_password")
        confirm_pwd = request.form.get("confirm_password")

        stored_user, stored_pass = load_credentials()

        if not verify_password(current_pwd or "", stored_pass):
            error = "Wrong current password"

        elif not new_pwd or len(new_pwd) < 8:
            error = "New password must be at least 8 characters"

        elif new_pwd != confirm_pwd:
            error = "Passwords don't match"

        else:
            with db_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE credentials
                    SET password = ?
                    WHERE username = ?
                """, (hash_password(new_pwd), stored_user))

            message = "Password updated"

    return render_template("change_password.html",
                           message=message,
                           error=error)


@app.route("/leaves", methods=["GET", "POST"])
def leaves():
    if require_login():
        return redirect(url_for("home"))

    students = load_students()
    message = None
    error = None

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            enrollment = request.form.get("enrollment")
            leave_date = request.form.get("leave_date")
            reason = request.form.get("reason", "").strip()

            if not enrollment or not leave_date:
                error = "Please select student and date"
            else:
                with db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "SELECT id FROM leaves WHERE enrollment = ? AND leave_date = ?",
                        (enrollment, leave_date)
                    )
                    if cursor.fetchone():
                        error = "Leave already exists for this student on this date"
                    else:
                        cursor.execute(
                            "INSERT INTO leaves (enrollment, leave_date, reason, approved) VALUES (?, ?, ?, 1)",
                            (enrollment, leave_date, reason)
                        )
                        message = "Leave added successfully!"

        elif action == "delete":
            leave_id = request.form.get("leave_id")
            if leave_id:
                with db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM leaves WHERE id = ?", (leave_id,))
                message = "Leave removed."

        elif action == "toggle":
            leave_id = request.form.get("leave_id")
            if leave_id:
                with db_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE leaves SET approved = CASE WHEN approved=1 THEN 0 ELSE 1 END WHERE id = ?",
                        (leave_id,)
                    )
                message = "Leave status updated."

    with db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT l.id, l.enrollment, s.name, l.leave_date, l.reason, l.approved
            FROM leaves l
            LEFT JOIN students s ON l.enrollment = s.enrollment
            ORDER BY l.leave_date DESC
        """)
        all_leaves = [
            {"id": r[0], "enrollment": r[1], "name": r[2] or r[1],
             "date": r[3], "reason": r[4] or "—", "approved": r[5]}
            for r in cursor.fetchall()
        ]

    return render_template("leaves.html",
                           students=students,
                           all_leaves=all_leaves,
                           message=message,
                           error=error)


# -------------------- RUN --------------------

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
