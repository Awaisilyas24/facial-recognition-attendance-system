import os
os.environ['PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION'] = 'python'

import cv2
import face_recognition
import pickle
import numpy as np
import time
from threading import Thread, Lock
from datetime import datetime, timedelta

from livenessDetection import LivenessDetector
from db_manager import db_connection


# =================================================================
#  CONFIG
# =================================================================
ENCODINGS_PATH    = "TrainingImageLabel/encodings.pkl"
THRESHOLD         = 0.50          # Face match distance threshold
PROCESS_EVERY_N   = 3             # Process every Nth frame
LIVENESS_CONFIRM  = 2             # Liveness frames needed
COOLDOWN_HOURS    = 1             # Hours before student can re-mark
ABSENT_CHECK_MINS = 5             # Absent checker interval (minutes)
ABSENT_AFTER_MINS = 60            # Mark absent after X minutes of session


# =================================================================
#  STATE  (enrollment -> datetime of last mark)
# =================================================================
marked_dict  = {}   # { sid: datetime }
msg_text     = ""
msg_expiry   = 0.0
session_start = datetime.now()   # When this session started


# =================================================================
#  CAMERA  — instant open, no lag
# =================================================================
class VideoStream:
    def __init__(self, src=0):
        self.stream = cv2.VideoCapture(src, cv2.CAP_DSHOW)
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.stream.set(cv2.CAP_PROP_FPS, 30)
        self.stream.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.stream.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        self.grabbed, self.frame = self.stream.read()
        self.stopped = False
        self._lock   = Lock()

    def start(self):
        Thread(target=self._update, daemon=True).start()
        return self

    def _update(self):
        while not self.stopped:
            ok, frm = self.stream.read()
            if ok:
                with self._lock:
                    self.frame = frm

    def read(self):
        with self._lock:
            return self.frame.copy() if self.frame is not None else None

    def stop(self):
        self.stopped = True
        time.sleep(0.05)
        self.stream.release()


# =================================================================
#  YUNET DETECTOR
# =================================================================
_detector = cv2.FaceDetectorYN.create(
    "face_detection_yunet_2023mar.onnx",
    "",
    (224, 224),
    score_threshold=0.50,
    nms_threshold=0.3,
    top_k=50
)


# =================================================================
#  UI HELPERS
# =================================================================
_pulse = 0.0
_pdir  = 1

def _draw_top_bar(frame, text, color=(0, 255, 255)):
    global _pulse, _pdir
    _pulse += _pdir * 0.03
    if _pulse >= 0.8: _pdir = -1
    if _pulse <= 0.3: _pdir =  1
    ov = frame.copy()
    h, w = frame.shape[:2]
    cv2.rectangle(ov, (0, 0), (w, 60), (0, 0, 0), -1)
    cv2.addWeighted(ov, _pulse, frame, 1 - _pulse, 0, frame)
    cv2.putText(frame, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.85, color, 2)

def _draw_status(frame, status):
    h, w = frame.shape[:2]
    clr  = (0, 220, 0) if status == "LIVE" else (0, 220, 220)
    r    = int(6 + abs(np.sin(time.time() * 6)) * 4)
    cv2.circle(frame, (w - 28, 28), r, clr, -1)
    cv2.putText(frame, status, (w - 160, 36),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, clr, 2)


# =================================================================
#  DATA LOADING
# =================================================================
def _load_today_marked():
    """Load today's already-marked attendance into marked_dict."""
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        with db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT enrollment, time FROM attendance WHERE date=? AND status='Present'",
                (today,)
            )
            for enrollment, t in cur.fetchall():
                try:
                    dt = datetime.strptime(f"{today} {t}", "%Y-%m-%d %H:%M:%S")
                    marked_dict[str(enrollment).strip()] = dt
                except Exception:
                    marked_dict[str(enrollment).strip()] = datetime.now()
        print(f"[INFO] Loaded {len(marked_dict)} already-marked students for today")
    except Exception as e:
        print("[DB load error]", e)


def _load_encodings_and_students():
    known_encs, known_ids = [], []

    if os.path.exists(ENCODINGS_PATH):
        with open(ENCODINGS_PATH, "rb") as f:
            data       = pickle.load(f)
            known_encs = data.get("encodings", [])
            known_ids  = [str(x).strip() for x in data.get("ids", [])]

    known_encs = np.asarray(known_encs, dtype=np.float32) if known_encs else np.array([])

    id_to_name = {}
    try:
        with db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT enrollment, name FROM students")
            for enrollment, name in cur.fetchall():
                key = str(enrollment).strip()
                val = str(name).strip()
                id_to_name[key] = val
                try:
                    id_to_name[str(int(key))] = val
                except ValueError:
                    pass
    except Exception as e:
        print("[DB]", e)

    print(f"[INFO] Encodings: {len(known_encs)} | Students in DB: {len(set(id_to_name.values()))}")
    print(f"[DEBUG] Pickle IDs : {known_ids[:8]}")
    print(f"[DEBUG] DB keys    : {list(id_to_name.keys())[:8]}")

    return known_encs, known_ids, id_to_name


def _resolve_name(sid, id_to_name):
    """Find student name for any enrollment ID format."""
    sid = str(sid).strip()

    if sid in id_to_name:
        return id_to_name[sid], sid

    try:
        norm = str(int(sid))
        if norm in id_to_name:
            return id_to_name[norm], norm
    except ValueError:
        pass

    for k, v in id_to_name.items():
        if k.lower() == sid.lower():
            return v, k

    for k, v in id_to_name.items():
        if sid in k or k in sid:
            return v, k

    print(f"[WARN] No name for sid='{sid}'  |  DB keys sample: {list(id_to_name.keys())[:5]}")
    return sid, sid


# =================================================================
#  MARK ATTENDANCE  (Present)
# =================================================================
def _mark_attendance(sid, name):
    global msg_text, msg_expiry

    now_dt = datetime.now()
    today  = now_dt.strftime("%Y-%m-%d")
    now    = now_dt.strftime("%H:%M:%S")

    # ── 1-hour cooldown check ────────────────────────────────────
    if sid in marked_dict:
        last_time = marked_dict[sid]
        diff      = now_dt - last_time

        if diff < timedelta(hours=COOLDOWN_HOURS):
            remaining = timedelta(hours=COOLDOWN_HOURS) - diff
            mins      = int(remaining.total_seconds() // 60)
            secs      = int(remaining.total_seconds() % 60)
            msg_text   = f"  Already Marked!  Next in {mins}m {secs}s  "
            msg_expiry = time.time() + 3
            return  # Do nothing

    # ── Mark as Present ─────────────────────────────────────────
    try:
        with db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                '''INSERT INTO attendance (enrollment, name, date, time, status)
                   VALUES (?, ?, ?, ?, 'Present')
                   ON CONFLICT(enrollment, date)
                   DO UPDATE SET time=excluded.time, status='Present'
                ''',
                (sid, name, today, now)
            )
        marked_dict[sid] = now_dt
        msg_text   = f"  Attendance Marked: {name}  "
        msg_expiry = time.time() + 3
        print(f"✅  Present  |  {name}  ({sid})  {now}")
    except Exception as e:
        print("[DB mark error]", e)


# =================================================================
#  AUTO ABSENT CHECKER  (background thread)
# =================================================================
def _auto_mark_absent(id_to_name):
    """
    Runs every ABSENT_CHECK_MINS minutes.
    Any student NOT in marked_dict after ABSENT_AFTER_MINS
    from session start → marked Absent.
    """
    while True:
        time.sleep(ABSENT_CHECK_MINS * 60)

        now_dt  = datetime.now()
        elapsed = (now_dt - session_start).total_seconds() / 60

        # Only start marking absent after ABSENT_AFTER_MINS
        if elapsed < ABSENT_AFTER_MINS:
            remaining = int(ABSENT_AFTER_MINS - elapsed)
            print(f"[Absent Checker] Waiting... {remaining} min left before absent marking")
            continue

        _check_and_mark_absent(id_to_name, now_dt)


def _check_and_mark_absent(id_to_name, now_dt=None):
    if now_dt is None:
        now_dt = datetime.now()

    today = now_dt.strftime("%Y-%m-%d")
    count = 0

    try:
        with db_connection() as conn:
            cur = conn.cursor()

            for enrollment, name in id_to_name.items():
                # Skip int-normalised duplicates (only process original keys)
                try:
                    if enrollment != str(int(enrollment)):
                        continue
                except ValueError:
                    pass

                sid = str(enrollment).strip()

                # Already marked Present today?
                if sid in marked_dict:
                    continue

                # Check DB (in case another session marked it)
                cur.execute(
                    "SELECT status FROM attendance WHERE enrollment=? AND date=?",
                    (sid, today)
                )
                row = cur.fetchone()

                if row is None:
                    # Not in DB at all → mark Absent
                    cur.execute(
                        '''INSERT OR IGNORE INTO attendance
                           (enrollment, name, date, time, status)
                           VALUES (?, ?, ?, '--:--:--', 'Absent')
                        ''',
                        (sid, name, today)
                    )
                    count += 1
                    print(f"❌  Absent  |  {name}  ({sid})")

                elif row[0] == 'Absent':
                    pass  # Already absent, no change

        if count:
            print(f"[Absent Checker] Marked {count} student(s) Absent for {today}")
        else:
            print(f"[Absent Checker] All students accounted for {today}")

    except Exception as e:
        print("[Absent checker error]", e)


# =================================================================
#  DRAW FACE BOX
# =================================================================
def _draw_box(frame, top, right, bottom, left, name, sid, color):
    H, W = frame.shape[:2]

    cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

    bar_y1 = max(top, 0)
    bar_y2 = min(top + 28, bottom - 24, H)
    cv2.rectangle(frame, (left, bar_y1), (right, bar_y2), color, cv2.FILLED)

    box_w      = max(right - left, 1)
    font_scale = min(0.50, box_w / 220.0)

    clean_name = name.encode('ascii', 'ignore').decode('ascii').strip().lstrip('? ').strip()

    cv2.putText(frame, clean_name,
                (left + 5, bar_y1 + 20),
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), 1, cv2.LINE_AA)

    id_y1 = max(bottom - 22, bar_y2)
    id_y2 = min(bottom, H)
    cv2.rectangle(frame, (left, id_y1), (right, id_y2), color, cv2.FILLED)
    cv2.putText(frame, f"ID:{sid}",
                (left + 5, id_y2 - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.40, (0, 0, 0), 1, cv2.LINE_AA)


# =================================================================
#  MAIN
# =================================================================
def run_attendance():
    global msg_text, msg_expiry, session_start

    session_start = datetime.now()

    _load_today_marked()
    known_encs, known_ids, id_to_name = _load_encodings_and_students()

    liveness     = LivenessDetector()
    live_counter = {}

    # ── Start absent checker thread ──────────────────────────────
    absent_thread = Thread(
        target=_auto_mark_absent,
        args=(id_to_name,),
        daemon=True
    )
    absent_thread.start()
    print(f"🕐 Absent checker started | Marks absent after {ABSENT_AFTER_MINS} min | checks every {ABSENT_CHECK_MINS} min")

    # ── Start camera ─────────────────────────────────────────────
    vs = VideoStream().start()
    time.sleep(0.3)

    frame_count    = 0
    start_time     = time.time()
    face_locations = []
    face_results   = []

    print("🚀  Attendance running  |  Q = quit")

    while True:
        frame = vs.read()
        if frame is None:
            continue

        frame_count += 1

        # ── Recognition every Nth frame ──────────────────────────
        if frame_count % PROCESS_EVERY_N == 0:

            small = cv2.resize(frame, (224, 224))
            _detector.setInputSize((224, 224))
            _, faces = _detector.detect(small)

            face_locations = []
            if faces is not None:
                for face in faces[:4]:
                    x = max(0, int(face[0]))
                    y = max(0, int(face[1]))
                    w = int(face[2])
                    h = int(face[3])
                    face_locations.append((y, x + w, y + h, x))

            rgb       = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
            encodings = face_recognition.face_encodings(
                rgb, face_locations, num_jitters=0, model="small"
            )

            face_results = []
            for enc in encodings:
                name  = "Unknown"
                sid   = ""
                color = (0, 0, 200)

                if len(known_encs) > 0:
                    dists    = face_recognition.face_distance(known_encs, enc)
                    best_idx = int(np.argmin(dists))
                    best_d   = float(dists[best_idx])

                    if best_d < THRESHOLD:
                        raw_sid   = known_ids[best_idx]
                        name, sid = _resolve_name(raw_sid, id_to_name)

                        # Unregistered student → mark mat karo
                        if name == sid:
                            color = (0, 0, 200)  # Red box
                            face_results.append(("Unknown", sid, color))
                            continue

                        # Already marked check
                        if sid in marked_dict:
                            diff = datetime.now() - marked_dict[sid]
                            if diff < timedelta(hours=COOLDOWN_HOURS):
                                remaining = timedelta(hours=COOLDOWN_HOURS) - diff
                                mins = int(remaining.total_seconds() // 60)
                                secs = int(remaining.total_seconds() % 60)
                                msg_text   = f"  Already Marked! Next in {mins}m {secs}s  "
                                msg_expiry = time.time() + 3
                                color = (0, 200, 0)  # Green
                            else:
                                color = (0, 200, 255)  # Yellow = can re-mark
                        else:
                            is_live = liveness.check_liveness(frame, sid=sid)
                            live_counter[sid] = live_counter.get(sid, 0) + (1 if is_live else -live_counter.get(sid, 0))

                            if live_counter.get(sid, 0) >= LIVENESS_CONFIRM:
                                _mark_attendance(sid, name)
                                color = (0, 200, 0)
                            else:
                                color = (0, 200, 255)

                face_results.append((name, sid, color))

        # ── Draw ─────────────────────────────────────────────────
        H, W = frame.shape[:2]
        sx   = W / 224.0
        sy   = H / 224.0

        for (top, right, bottom, left), (name, sid, color) in zip(face_locations, face_results):
            l = int(left   * sx)
            r = int(right  * sx)
            t = int(top    * sy)
            b = int(bottom * sy)
            _draw_box(frame, t, r, b, l, name, sid, color)

        # ── Top notification bar ──────────────────────────────────
        if time.time() < msg_expiry:
            # Already Marked = red, Present = cyan
            bar_color = (0, 100, 255) if "Already" in msg_text else (0, 255, 255)
            _draw_top_bar(frame, msg_text, color=bar_color)

        _draw_status(frame, "LIVE" if face_results else "SCANNING")

        fps = frame_count / max(time.time() - start_time, 0.001)
        cv2.putText(frame, f"FPS {int(fps)}", (8, H - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80, 80, 80), 1)

        cv2.imshow("GCUF Attendance System", frame)
        if cv2.waitKey(1) & 0xFF in (ord('q'), ord('Q'), 27):
            break

    vs.stop()
    cv2.destroyAllWindows()
    print("Session ended.")