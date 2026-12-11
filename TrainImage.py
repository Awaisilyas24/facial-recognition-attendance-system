import os
import pickle
import face_recognition
import cv2
import numpy as np


def TrainImage(train_img_path, train_label_path=None, message=None, text_to_speech=None):
    """
    Incremental training: Adds new student encodings to existing pickle.
    Supports both numeric and string-format enrollment IDs (e.g. 2021-CS-001).
    """
    pickle_path = "TrainingImageLabel/encodings.pkl"
    os.makedirs("TrainingImageLabel", exist_ok=True)

    # Load existing encodings if available
    if os.path.exists(pickle_path):
        with open(pickle_path, "rb") as f:
            data = pickle.load(f)
        known_encodings = data.get("encodings", [])
        known_ids = data.get("ids", [])
    else:
        known_encodings = []
        known_ids = []

    if not os.path.exists(train_img_path):
        print("[ERROR] TrainingImage folder not found!")
        if message:
            message.config(text="❌ TrainingImage folder not found!", fg="#FF4444")
        return

    student_folders = [
        f for f in os.listdir(train_img_path)
        if os.path.isdir(os.path.join(train_img_path, f))
    ]

    if not student_folders:
        print("[ERROR] No student folders found!")
        if message:
            message.config(text="❌ No student folders found!", fg="#FF4444")
        return

    total_images = sum(
        len(os.listdir(os.path.join(train_img_path, f)))
        for f in student_folders
    )
    if total_images == 0:
        print("[ERROR] No images found!")
        if message:
            message.config(text="❌ No images found!", fg="#FF4444")
        return

    print(f"\n--- TRAINING STARTED | Total Images: {total_images} ---")

    processed = 0
    new_faces = 0

    for student_id_str in student_folders:
        # FIX: Removed isdigit() check — now supports any enrollment ID format
        # e.g. "2021-CS-001", "FA21-BCE-123", "12345" all work correctly
        student_dir = os.path.join(train_img_path, student_id_str)

        # Skip student if already in pickle (compare as string)
        if student_id_str in [str(k) for k in known_ids]:
            print(f"[SKIP] {student_id_str} already trained.")
            continue

        # Collect all valid encodings for this student across all images
        student_encodings = []
        for img_name in os.listdir(student_dir):
            img_path = os.path.join(student_dir, img_name)
            img = cv2.imread(img_path)
            if img is None:
                continue

            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            rgb = cv2.resize(rgb, (0, 0), fx=0.5, fy=0.5)
            boxes = face_recognition.face_locations(rgb, model="hog")

            if len(boxes) != 1:
                continue

            encoding = face_recognition.face_encodings(rgb, boxes)[0]
            student_encodings.append(encoding)

            processed += 1
            print(f"ID {student_id_str} | {processed}/{total_images}")

        if not student_encodings:
            print(f"[WARN] No valid face images found for {student_id_str}, skipping.")
            continue

        # Save ONE averaged encoding per student for speed and smaller pickle
        avg_encoding = np.mean(student_encodings, axis=0)
        known_encodings.append(avg_encoding)
        known_ids.append(student_id_str)   # FIX: Store as string, not int
        new_faces += 1

    if new_faces == 0:
        print("[INFO] No new faces to train!")
        if message:
            message.config(text="✅ No new faces to train")
        if text_to_speech:
            text_to_speech("No new faces to train")
        return

    # Save updated pickle
    with open(pickle_path, "wb") as f:
        pickle.dump({"encodings": known_encodings, "ids": known_ids}, f)

    print(f"\n✅ TRAINING COMPLETED | New Faces: {new_faces} | Total Faces: {len(known_encodings)}")

    if message:
        message.config(text=f"✅ Training Completed — {new_faces} new face(s) added", fg="#38BDF8")
    if text_to_speech:
        text_to_speech("Training completed successfully")