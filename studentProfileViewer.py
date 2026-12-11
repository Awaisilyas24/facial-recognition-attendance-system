import sqlite3
from tkinter import *
from tkinter import ttk

from create_db import get_connection, create_database


def show_profiles():
    create_database()

    win = Tk()
    win.title("Student Profiles")
    win.geometry("900x600")
    win.configure(bg="#1c1c1c")

    Label(win, text="Student Profile Viewer", fg="yellow", bg="#1c1c1c",
          font=("Verdana", 20, "bold")).pack(pady=20)

    # Left: student list
    left_frame = Frame(win, bg="#1c1c1c")
    left_frame.pack(side=LEFT, fill=Y, padx=20)

    # Right: student details
    right_frame = Frame(win, bg="#1c1c1c")
    right_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=20)

    # Load students from DB
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT enrollment, name FROM students ORDER BY name")
    students = cursor.fetchall()
    conn.close()

    if not students:
        Label(win, text="⚠ No student details found", fg="red", bg="#1c1c1c",
              font=("Verdana", 14)).pack(pady=20)
        win.mainloop()
        return

    student_listbox = Listbox(left_frame, font=("Verdana", 14), width=30, height=20,
                              bg="#2c2c2c", fg="white", selectbackground="#38BDF8")
    for enroll, name in students:
        student_listbox.insert(END, f"{enroll} - {name}")
    student_listbox.pack(pady=10)

    # Details panel
    details_label = Label(right_frame, text="Select a student to view details",
                          fg="white", bg="#1c1c1c", font=("Verdana", 14))
    details_label.pack(pady=10)

    attendance_tree = ttk.Treeview(right_frame, columns=("Date", "Time"), show="headings")
    attendance_tree.heading("Date", text="Date")
    attendance_tree.heading("Time", text="Time")
    attendance_tree.pack(fill=BOTH, expand=True, pady=10)

    def show_student_details(event):
        selection = student_listbox.get(student_listbox.curselection())
        enroll = selection.split(" - ")[0]
        name   = selection.split(" - ", 1)[1]

        details_label.config(text=f"Enrollment: {enroll}\nName: {name}")

        # Clear old records
        for item in attendance_tree.get_children():
            attendance_tree.delete(item)

        # Load attendance from DB
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT date, time FROM attendance WHERE enrollment = ? ORDER BY date DESC, time DESC",
            (enroll,)
        )
        rows = cursor.fetchall()
        conn.close()

        for date, time_ in rows:
            attendance_tree.insert("", END, values=(date, time_))

    student_listbox.bind("<<ListboxSelect>>", show_student_details)

    win.mainloop()
