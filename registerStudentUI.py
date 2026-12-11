import tkinter as tk
from tkinter import *
import takeImage
import TrainImage
import pyttsx3
import os

from takeImage import student_exists

# ----------------------------- Voice Engine -----------------------------
engine = pyttsx3.init()

def text_to_speech(text):
    engine.say(text)
    engine.runAndWait()


# ----------------------------- Paths -----------------------------
haar_path = "haarcascade_frontalface_default.xml"
train_img_path = "TrainingImage"
train_label_path = "TrainingImageLabel/encodings.pkl"

os.makedirs(train_img_path, exist_ok=True)


# ----------------------------- MAIN UI -----------------------------
def TakeImageUI():
    root = Toplevel()
    root.title("Student Enrollment - Secure Portal")
    root.geometry("850x650")
    root.configure(background="#050505")
    root.resizable(False, False)

    # ---------------- Header ----------------
    header = Frame(root, bg="#0F0F0F")
    header.pack(fill=X)

    Frame(root, bg="#38BDF8", height=2).pack(fill=X)

    Label(
        header,
        text="NEW STUDENT ENROLLMENT",
        bg="#0F0F0F",
        fg="#FFFFFF",
        font=("Helvetica", 20, "bold")
    ).pack(pady=25)

    # ---------------- Input ----------------
    input_frame = Frame(root, bg="#050505")
    input_frame.pack(pady=30)

    label_style = {
        "bg": "#050505",
        "fg": "#555555",
        "font": ("Segoe UI", 10, "bold")
    }

    def create_entry(parent, label_text, row):
        Label(parent, text=label_text, **label_style).grid(
            row=row * 2, column=0, sticky=W, padx=10
        )

        wrap = Frame(parent, bg="#1A1A1A", padx=1, pady=1)
        wrap.grid(row=row * 2 + 1, column=0, pady=(5, 20), padx=10)

        ent = Entry(
            wrap,
            width=35,
            bg="#0F0F0F",
            fg="#FFFFFF",
            insertbackground="white",
            font=("Segoe UI", 14),
            bd=0,
            highlightthickness=1,
            highlightbackground="#222222",
            highlightcolor="#38BDF8"
        )
        ent.pack()
        return ent

    txt_enroll = create_entry(input_frame, "ENROLLMENT NUMBER", 0)
    txt_name = create_entry(input_frame, "FULL NAME", 1)

    # ---------------- Status Box ----------------
    notification_frame = Frame(
        root,
        bg="#0A0A0A",
        highlightthickness=1,
        highlightbackground="#1A1A1A"
    )
    notification_frame.pack(pady=10, padx=50, fill=X)

    Label(
        root,
        text="SYSTEM STATUS LOG",
        bg="#050505",
        fg="#333333",
        font=("Segoe UI", 8, "bold")
    ).place(x=60, y=365)

    msg = Label(
        notification_frame,
        text="SYSTEM READY",
        bg="#0A0A0A",
        fg="#38BDF8",
        font=("Consolas", 11),
        width=40,
        height=4,
        justify=LEFT,
        padx=20
    )
    msg.pack()

    # ---------------- Logic ----------------
    def take_step():
        enroll = txt_enroll.get().strip()
        name = txt_name.get().strip()

        if not enroll or not name:
            msg.config(text="> ERROR: ALL FIELDS REQUIRED", fg="#FF4444")
            return

        if student_exists(enroll):
            msg.config(
                text=f"> ACCESS DENIED\n> ID {enroll} ALREADY EXISTS",
                fg="#FF4444"
            )
            text_to_speech("Registration failed. ID already exists.")
            return

        msg.config(
            text=f"> CAMERA INITIALIZED...\n> CAPTURING FACE FOR: {name.upper()}",
            fg="#FFFFFF"
        )
        root.update()

        takeImage.TakeImage(
            enroll,
            name,
            haar_path,
            train_img_path,
            msg,
            None,
            text_to_speech
        )

    def train_step():
        msg.config(
            text="> AI TRAINING STARTED\n> PROCESSING BIOMETRIC DATA...",
            fg="#38BDF8"
        )
        root.update()

        TrainImage.TrainImage(
            train_img_path,
            train_label_path,
            msg,
            text_to_speech
        )

    # ---------------- Buttons ----------------
    btn_frame = Frame(root, bg="#050505")
    btn_frame.pack(pady=30)

    def create_btn(text, command, color, col):
        outer = Frame(btn_frame, bg="#1A1A1A", padx=1, pady=1)
        outer.grid(row=0, column=col, padx=15)

        btn = Button(
            outer,
            text=text,
            command=command,
            bg="#0F0F0F",
            fg="#888888",
            font=("Segoe UI", 10, "bold"),
            bd=0,
            cursor="hand2",
            padx=30,
            pady=15,
            activebackground="#1A1A1A",
            activeforeground=color
        )
        btn.pack()

        def on_enter(e):
            btn.config(fg=color, bg="#151515")
            outer.config(bg=color)

        def on_leave(e):
            btn.config(fg="#888888", bg="#0F0F0F")
            outer.config(bg="#1A1A1A")

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)

    create_btn("1. CAPTURE FACE", take_step, "#FFFFFF", 0)
    create_btn("2. TRAIN DATASET", train_step, "#38BDF8", 1)