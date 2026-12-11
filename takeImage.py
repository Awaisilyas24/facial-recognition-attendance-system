from PIL import Image, ImageTk
import cv2
import os
import tkinter as tk

from db_manager import db_connection


# ---------------------- DATABASE FUNCTIONS ----------------------

def save_student_to_db(enroll, name):
    """Save student safely into DB."""
    try:
        with db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR IGNORE INTO students (enrollment, name) VALUES (?, ?)",
                (str(enroll), str(name))
            )

    except Exception as e:
        print(f"[DB ERROR] {e}")


def student_exists(enroll):
    """Check if student already exists."""
    try:
        with db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM students WHERE enrollment = ?",
                (str(enroll),)
            )
            return cursor.fetchone() is not None

    except Exception as e:
        print(f"[DB ERROR] {e}")
        return False


# ---------------------- MAIN FUNCTION ----------------------

def TakeImage(enroll, name, haar_path, train_img_path,
              message=None, err_screen=None, text_to_speech=None):

    if not enroll or not name:
        if err_screen:
            err_screen()
        return

    # Prevent duplicate entry
    if student_exists(enroll):
        if message:
            message.config(text=f"⚠️ ID {enroll} already exists!", fg="#FF4444")
        return

    # Create folder
    student_dir = os.path.join(train_img_path, str(enroll))
    os.makedirs(student_dir, exist_ok=True)

    # Camera setup
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cam.isOpened():
        if message:
            message.config(text="❌ Camera not found!", fg="#FF4444")
        return

    detector = cv2.CascadeClassifier(haar_path)

    sample_num = 0
    max_samples = 30
    frame_count = 0

    if text_to_speech:
        text_to_speech(f"Look at the camera, {name}")

    # ---------------- UI WINDOW ----------------
    root = tk.Toplevel()
    root.title(f"Registration: {name}")
    root.configure(bg="#080808")

    label = tk.Label(root, bg="#080808")
    label.pack(padx=10, pady=10)

    # ---------------- FRAME LOOP ----------------
    def update_frame():
        nonlocal sample_num, frame_count

        # FIX: Wrap entire update in try/finally so camera always releases
        try:
            ret, img = cam.read()
            if not ret:
                root.after(30, update_frame)
                return

            frame_count += 1

            if frame_count % 2 == 0:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                faces = detector.detectMultiScale(gray, 1.3, 5)

                for (x, y, w, h) in faces:
                    if sample_num >= max_samples:
                        break

                    sample_num += 1

                    face_img = gray[y:y + h, x:x + w]
                    face_img = cv2.resize(face_img, (200, 200))

                    file_path = os.path.join(
                        student_dir,
                        f"{enroll}_{sample_num}.jpg"
                    )
                    cv2.imwrite(file_path, face_img)

                    cv2.rectangle(img, (x, y), (x + w, y + h), (56, 189, 248), 2)
                    cv2.putText(
                        img,
                        f"{int((sample_num / max_samples) * 100)}%",
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (56, 189, 248),
                        2
                    )

            # Show in Tkinter
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)
            img_tk = ImageTk.PhotoImage(img_pil)

            label.imgtk = img_tk
            label.configure(image=img_tk)

            if sample_num < max_samples:
                root.after(30, update_frame)
            else:
                finish()

        except Exception as e:
            # FIX: If anything crashes mid-capture, always release camera
            print(f"[CAPTURE ERROR] {e}")
            finish()

    # ---------------- FINISH ----------------
    def finish():
        # FIX: Use try/finally so camera is released even if save_student_to_db fails
        try:
            save_student_to_db(enroll, name)

            if message:
                message.config(text=f"✅ {name} Registered Successfully!", fg="#38BDF8")

            if text_to_speech:
                text_to_speech("Registration completed")

        except Exception as e:
            print(f"[FINISH ERROR] {e}")
            if message:
                message.config(text=f"❌ Error saving student: {e}", fg="#FF4444")

        finally:
            # Always release camera regardless of what happened above
            if cam.isOpened():
                cam.release()
            if root.winfo_exists():
                root.destroy()

    root.after(500, update_frame)
    root.mainloop()