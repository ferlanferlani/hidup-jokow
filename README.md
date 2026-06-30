# Fist Detector — Hand Gesture + MP3 Sound

An OpenCV + MediaPipe app that detects a **closed fist** from your webcam. When you clench your fist, it plays an MP3 sound.

## Setup

### 1. Install dependencies

```bash
cd hidup-jokowi
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Add your sound file

Place your MP3 file at:

```
sounds/semangat.mp3
```

Or pass a custom path:

```bash
python fist_detector.py --sound /path/to/your-song.mp3
```

Supported formats: `.mp3`, `.wav`, `.ogg`, `.m4a`, `.aac`

### 3. Run

```bash
python fist_detector.py
```

- Point your hand at the camera
- **Clench your fist** → MP3 plays
- Press **`q`** to quit

## Options

| Flag | Description |
|------|-------------|
| `--sound PATH` | Custom sound file (MP3, WAV, etc.) |
| `--camera 0` | Camera index (try `1` if the camera does not open) |

## macOS camera permission

If you see `not authorized to capture video`:

1. Open **System Settings** → **Privacy & Security** → **Camera**
2. Enable access for the app running the script (Cursor, Terminal, iTerm, or Python)
3. Close the terminal, reopen it, and run the program again

## Notes

- Sound plays on the transition **open hand → closed fist** (not continuously while the fist is held).
- There is a **2-second cooldown** between plays to avoid spam.
- Good lighting helps hand detection accuracy.
- Uses the **MediaPipe Tasks API** (v0.10+). The `gesture_recognizer.task` model is downloaded automatically on first run (or is already in `models/`).
