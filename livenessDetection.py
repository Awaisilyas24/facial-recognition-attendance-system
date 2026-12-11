import os
os.environ['PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION'] = 'python'

import cv2
import mediapipe as mp
import time


class LivenessDetector:

    def __init__(self):
        self.mp_face_detection = mp.solutions.face_detection
        self.face_detection = self.mp_face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=0.4   # FIX: 0.6 → 0.4, faster confirm
        )

        # FIX: Per-student state dictionary
        # { sid: { detect_start, last_live_time } }
        self._faces = {}

        # FIX: 1.2s → 0.4s — real face ke liye itna kaafi
        self.REQUIRED_TIME = 0.4

        # Grace: confirmed hone ke baad 10 sec tak True raho
        self.LIVE_GRACE = 10.0

    def _get(self, sid):
        if sid not in self._faces:
            self._faces[sid] = {
                "detect_start":   None,
                "last_live_time": 0
            }
        return self._faces[sid]

    def check_liveness(self, frame, sid="default"):
        """
        frame : original BGR camera frame (any size)
        sid   : student enrollment ID — har student ka alag state
        """
        f   = self._get(sid)
        now = time.time()

        # Already confirmed live recently — no processing needed
        if now - f["last_live_time"] < self.LIVE_GRACE:
            return True

        # FIX: Process tiny 160x120 frame — much faster than 320x240
        small  = cv2.resize(frame, (160, 120))
        rgb    = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        result = self.face_detection.process(rgb)

        if not result or not result.detections:
            f["detect_start"] = None
            return False

        # Face present — start or continue timer
        if f["detect_start"] is None:
            f["detect_start"] = now

        elapsed = now - f["detect_start"]

        if elapsed >= self.REQUIRED_TIME:
            # Liveness confirmed
            f["last_live_time"] = now
            f["detect_start"]   = None
            return True

        return False

    def reset(self, sid=None):
        """Reset tracker for a specific student or all."""
        if sid:
            self._faces.pop(sid, None)
        else:
            self._faces.clear()