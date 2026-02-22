import numpy as np
from dataclasses import dataclass
from typing import Optional

@dataclass
class Vector2D:
    x: float
    y: float

    def magnitude(self) -> float:
        return float(np.sqrt(self.x**2 + self.y**2))

    def direction(self) -> Optional[str]:
        """بيقول الرمية ناحية إيه"""
        if self.magnitude() < 0.01:
            return None
        angle = float(np.degrees(np.arctan2(-self.y, self.x)))
        if -45 <= angle <= 45:
            return "RIGHT"
        elif 45 < angle <= 135:
            return "UP"
        elif angle > 135 or angle < -135:
            return "LEFT"
        else:
            return "DOWN"


def calculate_velocity(prev_pos: Vector2D, curr_pos: Vector2D, dt: float) -> Vector2D:
    """السرعة = الفرق في المكان ÷ الوقت"""
    if dt <= 0:
        return Vector2D(0, 0)
    return Vector2D(
        x=(curr_pos.x - prev_pos.x) / dt,
        y=(curr_pos.y - prev_pos.y) / dt
    )


def is_fist_closed(landmarks) -> bool:
    """
    بيشوف لو الإيد مقبوضة
    المنطق: رؤوس الأصابع أقل من مفاصلها = مقبوضة
    """
    # Finger tip IDs و PIP joint IDs في MediaPipe
    finger_tips  = [8, 12, 16, 20]   # سبابة، وسطى، بنصر، خنصر
    finger_pips  = [6, 10, 14, 18]   # المفصل الأوسط لكل إصبع

    closed_count = 0
    for tip_id, pip_id in zip(finger_tips, finger_pips):
        tip_y = landmarks[tip_id].y
        pip_y = landmarks[pip_id].y
        # في إحداثيات الصورة، لأعلى = قيمة أصغر
        if tip_y > pip_y:
            closed_count += 1

    # لو 3 أصابع أو أكتر مقبوضة = قبضة
    return closed_count >= 3