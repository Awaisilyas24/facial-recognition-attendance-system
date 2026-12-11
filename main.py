import tkinter as tk
from tkinter import *
from PIL import Image, ImageTk
import os
import threading
import automaticAttendance
import registerStudentUI
import attendanceReport
from create_db import create_database
from db_manager import db_connection, get_connection, verify_password
# ---------------- DB INIT ----------------
create_database()


# ---------------- MAIN WINDOW ----------------
root = Tk()
root.title("GCUF Stealth Attendance system")
root.geometry("1150x700")
root.configure(bg="#050505")
root.resizable(False, False)


# ---------------- ICON LOADER ----------------
def load_icon(path):
    if os.path.exists(path):
        img = Image.open(path).resize((80, 80))
        return ImageTk.PhotoImage(img)
    return None


reg_ico = load_icon("UI_Image/register.png")
att_ico = load_icon("UI_Image/attendance.png")
rep_ico = load_icon("UI_Image/ANALYTICS.png")


# ---------------- HEADER ----------------
header = Frame(root, bg="#0F0F0F")
header.pack(fill=X)

Label(
    header,
    text="Government College University Faisalabad",
    bg="#0F0F0F",
    fg="#aaaaaa",
    font=("Segoe UI", 9),
).pack(pady=(12, 0))

Label(
    header,
    text="Department of Information Technology",
    bg="#0F0F0F",
    fg="#777777",
    font=("Segoe UI", 8),
).pack()

Label(
    header,
    text="FACIAL RECOGNITION ATTENDANCE SYSTEM fsd",
    bg="#0F0F0F",
    fg="white",
    font=("Helvetica", 20, "bold"),
).pack(pady=(6, 14))

Frame(root, bg="#38BDF8", height=2).pack(fill=X)


# ---------------- PASSWORD FETCH ----------------
def get_stored_password_hash():
    """Returns the stored hashed password from DB."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT password FROM credentials LIMIT 1")
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None
    except Exception:
        return None


# ---------------- REGISTRATION (SECURE) ----------------
def open_registration():
    win = Toplevel(root)
    win.title("Security Check")
    win.geometry("380x260")
    win.configure(bg="#0F0F0F")
    win.resizable(False, False)
    win.grab_set()

    Label(
        win,
        text="ADMIN PASSWORD REQUIRED",
        bg="#0F0F0F",
        fg="#38BDF8",
        font=("Helvetica", 12, "bold")
    ).pack(pady=25)

    entry = Entry(
        win,
        show="*",
        font=("Segoe UI", 13),
        justify="center",
        bg="#1A1A1A",
        fg="white",
        insertbackground="white"
    )
    entry.pack(pady=10)
    entry.focus()

    error = Label(win, text="", bg="#0F0F0F", fg="red")
    error.pack()

    def verify():
        stored_hash = get_stored_password_hash()
        if stored_hash and verify_password(entry.get(), stored_hash):
            win.destroy()
            registerStudentUI.TakeImageUI()
        else:
            error.config(text="❌ Wrong Password")
            entry.delete(0, END)

    Button(
        win,
        text="UNLOCK",
        command=verify,
        bg="#38BDF8",
        fg="black",
        font=("Segoe UI", 10, "bold"),
        padx=25,
        pady=6
    ).pack(pady=15)

    win.bind("<Return>", lambda e: verify())


# ---------------- ATTENDANCE ----------------
def open_attendance():
    threading.Thread(
        target=automaticAttendance.run_attendance,
        daemon=True
    ).start()


# ---------------- REPORT ----------------
def open_report():
    attendanceReport.show_attendance_percentage()


# ---------------- CARD UI ----------------
frame = Frame(root, bg="#050505")
frame.pack(expand=True)


def create_card(text, icon, command, col):
    card = Frame(frame, bg="#111111", width=250, height=250)
    card.grid(row=0, column=col, padx=40, pady=80)
    card.pack_propagate(False)

    btn = Button(
        card,
        text=text,
        image=icon,
        compound=TOP,
        command=command,
        bg="#111111",
        fg="#AAAAAA",
        font=("Segoe UI", 12, "bold"),
        bd=0,
        cursor="hand2"
    )
    btn.pack(expand=True, fill=BOTH)

    def enter(e):
        card.config(bg="#1F1F1F")
        btn.config(fg="white")

    def leave(e):
        card.config(bg="#111111")
        btn.config(fg="#AAAAAA")

    card.bind("<Enter>", enter)
    card.bind("<Leave>", leave)


# ---------------- BUTTONS ----------------
create_card("REGISTER STUDENT", reg_ico, open_registration, 0)
create_card("START ATTENDANCE", att_ico, open_attendance, 1)
create_card("VIEW REPORT", rep_ico, open_report, 2)


# ---------------- FOOTER ----------------
footer = Frame(root, bg="#050505")
footer.pack(side=BOTTOM, fill=X, pady=20)

Button(
    footer,
    text="EXIT SYSTEM",
    command=root.destroy,
    bg="#FF4444",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    bd=0,
    padx=20,
    pady=8
).pack()


root.mainloop()