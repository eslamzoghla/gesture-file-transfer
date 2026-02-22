# 🤌 Gesture File Transfer

Transfer files from your laptop to an Android tablet using hand gestures — no cables, no apps, no buttons.

Close your fist → flick your wrist → the file flies to the tablet over WiFi.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.9-green) ![OpenCV](https://img.shields.io/badge/OpenCV-4.10-red) ![WebSocket](https://img.shields.io/badge/WebSocket-12.0-orange)

---

## ✨ Demo

| Laptop | Tablet |
|--------|--------|
| Camera detects fist + flick gesture | File arrives with cinematic animation |
| Image flies off screen in throw direction | Image enters from the same direction |

https://github.com/user-attachments/assets/000b4b55-8e8c-4a32-9e33-b58de8828251


---

## 🏗️ Architecture

```
Camera → MediaPipe → State Machine → WebSocket Server → Tablet (HTML/JS)
           (CV)         (Gesture)       (Network)         (Receiver)
```

**5-State Gesture Machine:**
```
IDLE → HOVERING → GRABBED → FLICKING → COOLDOWN
```

---

## 📁 Project Structure

```
gesture_transfer/
├── main.py                 # Entry point
├── receiver.html           # Tablet receiver (open in Chrome)
├── hand_landmarker.task    # MediaPipe model file
├── requirements.txt
├── gesture/
│   ├── detector.py         # MediaPipe hand detection
│   ├── state_machine.py    # 5-state gesture logic
│   └── utils.py            # Velocity & direction helpers
└── network/
    └── sender.py           # WebSocket server + file transfer
```

---

## ⚙️ Installation

```bash
git clone https://github.com/eslamzoghla/gesture-file-transfer.git
cd gesture-file-transfer

pip install -r requirements.txt
```

**Download the MediaPipe model:**
```bash
curl -o hand_landmarker.task https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
```

---

## 🚀 Usage

**1. Find your laptop's IP:**
```bash
# Windows
ipconfig
# Look for: IPv4 Address → e.g. 192.168.X.X
```

**2. Update the IP in `receiver.html`:**
```javascript
const SERVER_IP = "192.168.X.X";  // ← your laptop IP
```

**3. Run the laptop server:**
```bash
python main.py
# A file picker dialog will open → select your image
```

**4. Serve receiver.html to the tablet:**
```bash
python -m http.server 8080
# Open http://192.168.X.X:8080/receiver.html on tablet Chrome
```

**5. Make the gesture:**
- Show your hand ✋
- Close your fist 👊
- Flick toward the tablet 🤾
- File transfers wirelessly ✅

---

## 🔧 Tuning Gesture Sensitivity

In `gesture/state_machine.py`:

```python
FLICK_VELOCITY_THRESHOLD = 0.4   # lower = more sensitive
GRAB_HOLD_TIME           = 0.1   # seconds to hold fist before flick
COOLDOWN_DURATION        = 1.0   # seconds between transfers
```

---

## 🛠️ Tech Stack

- **Computer Vision:** MediaPipe Hand Landmarker + OpenCV
- **Gesture Logic:** Custom 5-state machine with velocity thresholds
- **Networking:** WebSocket (asyncio + websockets library)
- **File Transfer:** Chunked binary transfer over WebSocket
- **Tablet Receiver:** Pure HTML + JavaScript (no app needed)

---

## 📋 Requirements

- Python 3.10+
- Laptop with webcam
- Android tablet with Chrome browser
- Both devices on the same WiFi network

