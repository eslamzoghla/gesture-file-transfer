import cv2
import time
import threading
import tkinter as tk
from tkinter import filedialog
import numpy as np
from gesture.detector import HandDetector
from gesture.state_machine import GestureStateMachine, GestureState
from network.sender import FileSender

# ── الأبعاد في مكان واحد ──
FRAME_W = 1280
FRAME_H = 720


def pick_file() -> str:
    root = tk.Tk()
    root.withdraw()
    path = filedialog.askopenfilename(
        title="اختار الصورة",
        filetypes=[("Images", "*.jpg *.jpeg *.png *.gif *.bmp *.webp"),
                   ("All files", "*.*")]
    )
    root.destroy()
    return path


class ImageAnimator:
    """بيرسم الصورة على الشاشة ويحركها"""

    THUMB_W = 240
    THUMB_H = 180

    def __init__(self, filepath: str, frame_w: int, frame_h: int):
        img = cv2.imread(filepath)
        self.thumb = cv2.resize(img, (self.THUMB_W, self.THUMB_H))
        self.fw = frame_w
        self.fh = frame_h
        self.reset()

    def reset(self):
        self.visible = False
        self.flying  = False
        self.x = float(self.fw // 2 - self.THUMB_W // 2)
        self.y = float(self.fh // 2 - self.THUMB_H // 2)
        self.vx    = 0.0
        self.vy    = 0.0
        self.alpha = 1.0

    def show_in_hand(self, hand_x: int, hand_y: int):
        """الصورة ثابتة في النص دايماً"""
        self.visible = True
        self.flying  = False
        self.x = float(self.fw // 2 - self.THUMB_W // 2)
        self.y = float(self.fh // 2 - self.THUMB_H // 2)
        self.alpha = 1.0

    def throw(self, direction: str):
        """ابعت الصورة تتطير"""
        self.flying = True
        speed = 55.0
        vectors = {
            "RIGHT": ( speed,      0),
            "LEFT":  (-speed,      0),
            "UP":    (     0, -speed),
            "DOWN":  (     0,  speed),
        }
        self.vx, self.vy = vectors.get(direction, (speed, 0))

    def update_and_draw(self, frame):
        if not self.visible:
            return frame

        if self.flying:
            self.x     += self.vx
            self.y     += self.vy
            self.alpha -= 0.04
            if self.alpha <= 0:
                self.reset()
                return frame

        x1 = int(self.x)
        y1 = int(self.y)
        x2 = x1 + self.THUMB_W
        y2 = y1 + self.THUMB_H

        # تأكد في الحدود
        if x1 < 0 or y1 < 0 or x2 > self.fw or y2 > self.fh:
            if self.flying:
                self.reset()
            return frame

        roi     = frame[y1:y2, x1:x2]
        blended = cv2.addWeighted(self.thumb, self.alpha, roi, 1 - self.alpha, 0)
        frame[y1:y2, x1:x2] = blended

        # إطار حوالين الصورة
        color = (0, 255, 255) if not self.flying else (0, 165, 255)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        return frame


def draw_overlay(frame, state, velocity):
    colors = {
        GestureState.IDLE:     (128, 128, 128),
        GestureState.HOVERING: (0, 255, 255),
        GestureState.GRABBED:  (0, 165, 255),
        GestureState.FLICKING: (0, 255, 0),
        GestureState.COOLDOWN: (0, 0, 255),
    }
    color = colors.get(state, (255, 255, 255))
    cv2.putText(frame, f"State: {state.name}", (30, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 1.4, color, 2)
    bar = int(min(velocity * 150, 400))
    cv2.rectangle(frame, (30, 75), (30 + bar, 100), color, -1)
    return frame


def main():
    FILE_TO_SEND = pick_file()
    if not FILE_TO_SEND:
        print("❌ ما اخترتش ملف!")
        return
    print(f"✅ الملف: {FILE_TO_SEND}")

    sender = FileSender(port=8765)

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
    cap.set(cv2.CAP_PROP_FPS, 30)

    # اقرأ الأبعاد الفعلية من الكاميرا
    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"📷 الكاميرا: {actual_w}x{actual_h}")

    animator = ImageAnimator(FILE_TO_SEND, actual_w, actual_h)

    def on_flick(direction: str):
        print(f"🤾 رمية ناحية: {direction}")
        animator.throw(direction)

        def delayed_send():
            time.sleep(1.2)
            sender.send_file(FILE_TO_SEND, direction)

        threading.Thread(target=delayed_send, daemon=True).start()

    machine  = GestureStateMachine(on_flick=on_flick)
    detector = HandDetector()

    # ── Fullscreen ──
    cv2.namedWindow("Gesture Transfer", cv2.WINDOW_NORMAL)
    cv2.setWindowProperty("Gesture Transfer",
                          cv2.WND_PROP_FULLSCREEN,
                          cv2.WINDOW_FULLSCREEN)

    print("🎥 شغال! اضغط Q للخروج")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ مشكلة في الكاميرا")
            break

        frame = cv2.flip(frame, 1)
        landmarks, frame = detector.detect(frame)
        state = machine.update(landmarks)

        # لو إيد ماسكة — وريّ الصورة في النص
        if state == GestureState.GRABBED and landmarks:
            hx = int(landmarks[0].x * actual_w)
            hy = int(landmarks[0].y * actual_h)
            animator.show_in_hand(hx, hy)
        elif state == GestureState.IDLE and not animator.flying:
            animator.visible = False

        frame = animator.update_and_draw(frame)
        frame = draw_overlay(frame, state, machine.current_velocity.magnitude())

        cv2.imshow("Gesture Transfer", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    detector.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()