import time
from enum import Enum, auto
from typing import Optional, Callable
from .utils import Vector2D, calculate_velocity, is_fist_closed



class GestureState(Enum):
    IDLE      = auto()   # مفيش إيد
    HOVERING  = auto()   # إيد مفتوحة ظهرت
    GRABBED   = auto()   # إيد مقبوضة
    FLICKING  = auto()   # بترمي
    COOLDOWN  = auto()   # استنى متبعتش تاني فوراً


# الثوابت — عدّلها على حسب كاميرتك
FLICK_VELOCITY_THRESHOLD = 0.4   # خفّضنا كتير
GRAB_HOLD_TIME           = 0.1   # أسرع استجابة
COOLDOWN_DURATION        = 1.0


class GestureStateMachine:
    def __init__(self, on_flick: Callable[[str], None]):
        """
        on_flick: function بتتفعّل لما الرمية تتكشف
                  بتاخد direction: "RIGHT" / "LEFT" / "UP" / "DOWN"
        """
        self.state       = GestureState.IDLE
        self.on_flick    = on_flick

        self._prev_pos   : Optional[Vector2D] = None
        self._prev_time  : float = 0.0
        self._grab_start : float = 0.0
        self._cooldown_start: float = 0.0

        self.current_velocity = Vector2D(0, 0)
        self.current_direction: Optional[str] = None

    def update(self, landmarks) -> GestureState:
        """
        بتاخد landmarks من MediaPipe كل فريم
        وبترجع الحالة الحالية
        """
        now = time.time()

        # لو في cooldown — استنى
        if self.state == GestureState.COOLDOWN:
            if now - self._cooldown_start >= COOLDOWN_DURATION:
                self._transition(GestureState.IDLE)
            return self.state

        # لو مفيش إيد في الصورة
        if landmarks is None:
            self._transition(GestureState.IDLE)
            self._prev_pos = None
            return self.state

        # موضع إيد الحالي (استخدم نقطة المعصم = 0)
        wrist = landmarks[0]
        curr_pos = Vector2D(wrist.x, wrist.y)

        # احسب السرعة
        if self._prev_pos and self._prev_time:
            dt = now - self._prev_time
            self.current_velocity = calculate_velocity(
                self._prev_pos, curr_pos, dt
            )
            self.current_direction = self.current_velocity.direction()

        self._prev_pos  = curr_pos
        self._prev_time = now

        # الإيد مقبوضة؟
        fist = is_fist_closed(landmarks)

        # ---- منطق الانتقال بين الحالات ----
        if self.state == GestureState.IDLE:
            self._transition(GestureState.HOVERING)

        elif self.state == GestureState.HOVERING:
            if fist:
                self._grab_start = now
                self._transition(GestureState.GRABBED)

        elif self.state == GestureState.GRABBED:
            if not fist:
                if now - self._grab_start > 0.05:  # تجاهل فتح سريع جداً
                    self._transition(GestureState.HOVERING)
            elif self.current_velocity.magnitude() >= FLICK_VELOCITY_THRESHOLD:
                held_time = now - self._grab_start
                if held_time >= GRAB_HOLD_TIME:
                    self._transition(GestureState.FLICKING)
                    self._fire_flick()

        return self.state

    def _fire_flick(self):
        """بتطلق الحدث وتدخل Cooldown"""
        direction = self.current_direction or "RIGHT"
        print(f"🤾 رمية ناحية: {direction} | سرعة: {self.current_velocity.magnitude():.2f}")
        self.on_flick(direction)
        self._cooldown_start = time.time()
        self._transition(GestureState.COOLDOWN)

    def _transition(self, new_state: GestureState):
        if self.state != new_state:
            print(f"  حالة: {self.state.name} → {new_state.name}")
            self.state = new_state