#!/usr/bin/env python3
"""
Deteksi kepalan tangan (fist) dari webcam.
Saat tangan mengepal, program memutar file MP3.
"""

import argparse
import platform
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    GestureRecognizer,
    GestureRecognizerOptions,
    HandLandmarksConnections,
    RunningMode,
    drawing_utils,
    drawing_styles,
)

# --- Konfigurasi ---
SOUNDS_DIR = Path(__file__).parent / "sounds"
MODELS_DIR = Path(__file__).parent / "models"
MODEL_PATH = MODELS_DIR / "gesture_recognizer.task"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task"
)
COOLDOWN_SECONDS = 2.0
GESTURE_SCORE_THRESHOLD = 0.5


def find_default_sound() -> Path:
    default_mp3 = SOUNDS_DIR / "semangat.mp3"
    if default_mp3.exists():
        return default_mp3

    mp3_files = sorted(SOUNDS_DIR.glob("*.mp3"))
    if mp3_files:
        return mp3_files[0]

    for name in ("semangat.wav", "semangat.ogg"):
        path = SOUNDS_DIR / name
        if path.exists():
            return path

    return default_mp3


def ensure_model() -> Path:
    if MODEL_PATH.exists():
        return MODEL_PATH
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Mengunduh model MediaPipe ke {MODEL_PATH} ...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    return MODEL_PATH


class SoundPlayer:
    SUPPORTED = {".mp3", ".wav", ".ogg", ".m4a", ".aac"}

    def __init__(self, sound_path: Path):
        if not sound_path.exists():
            raise FileNotFoundError(
                f"File suara tidak ditemukan: {sound_path}\n"
                f"Letakkan file MP3 di sounds/semangat.mp3 atau gunakan --sound"
            )
        if sound_path.suffix.lower() not in self.SUPPORTED:
            raise ValueError(
                f"Format tidak didukung: {sound_path.suffix}\n"
                f"Gunakan MP3, WAV, OGG, M4A, atau AAC."
            )
        self.sound_path = sound_path.resolve()
        self.last_played = 0.0
        self._process = None

    def _stop_current(self):
        if self._process and self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                self._process.kill()

    def play(self) -> bool:
        now = time.time()
        if now - self.last_played < COOLDOWN_SECONDS:
            return False

        self._stop_current()

        system = platform.system()
        if system == "Darwin":
            self._process = subprocess.Popen(["afplay", str(self.sound_path)])
        elif system == "Windows":
            import winsound

            if self.sound_path.suffix.lower() == ".wav":
                winsound.PlaySound(str(self.sound_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            else:
                os.startfile(str(self.sound_path))
        else:
            for cmd in (["mpg123", "-q"], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]):
                try:
                    self._process = subprocess.Popen([*cmd, str(self.sound_path)])
                    break
                except FileNotFoundError:
                    continue
            else:
                raise RuntimeError("Install mpg123 atau ffmpeg untuk pemutaran suara di Linux.")

        self.last_played = now
        return True


def draw_status(frame, text: str, color: tuple):
    cv2.rectangle(frame, (10, 10), (420, 60), (0, 0, 0), -1)
    cv2.putText(frame, text, (20, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)


def is_closed_fist(result) -> bool:
    if not result.gestures:
        return False
    for gesture_list in result.gestures:
        if not gesture_list:
            continue
        top = gesture_list[0]
        if top.category_name == "Closed_Fist" and top.score >= GESTURE_SCORE_THRESHOLD:
            return True
    return False


def draw_hands(frame, result):
    for hand_landmarks in result.hand_landmarks:
        drawing_utils.draw_landmarks(
            frame,
            hand_landmarks,
            HandLandmarksConnections.HAND_CONNECTIONS,
            drawing_styles.get_default_hand_landmarks_style(),
            drawing_styles.get_default_hand_connections_style(),
        )


def print_camera_permission_help():
    print(
        "\nKamera tidak bisa diakses. Di macOS, izinkan akses kamera:\n"
        "  1. Buka System Settings → Privacy & Security → Camera\n"
        "  2. Aktifkan toggle untuk aplikasi yang menjalankan script ini\n"
        "     (Cursor, Terminal, iTerm, atau Python)\n"
        "  3. Tutup terminal, buka lagi, lalu jalankan ulang program\n"
        "\nJika popup izin kamera muncul, klik Allow.\n",
        file=sys.stderr,
    )


def open_camera(preferred_index: int | None = None) -> cv2.VideoCapture | None:
    """Buka kamera; di Mac pakai backend AVFoundation."""
    backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
    indices = [preferred_index] if preferred_index is not None else [0, 1, 2]

    for index in indices:
        cap = cv2.VideoCapture(index, backend)
        if cap.isOpened():
            ok, _ = cap.read()
            if ok:
                print(f"Kamera terbuka (indeks {index}).")
                return cap
            cap.release()

    return None


def main():
    parser = argparse.ArgumentParser(description="Deteksi kepalan tangan + putar MP3")
    parser.add_argument(
        "--sound",
        type=Path,
        default=None,
        help="Path ke file suara MP3/WAV (default: sounds/semangat.mp3 atau .wav)",
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=None,
        help="Indeks kamera (default: coba 0, 1, 2 otomatis)",
    )
    args = parser.parse_args()

    sound_path = args.sound or find_default_sound()

    try:
        player = SoundPlayer(sound_path)
    except (FileNotFoundError, ValueError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)

    print(f"Suara aktif: {sound_path.name} ({sound_path})")

    model_path = ensure_model()

    options = GestureRecognizerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.7,
        min_tracking_confidence=0.6,
    )
    recognizer = GestureRecognizer.create_from_options(options)

    cap = open_camera(args.camera)
    if cap is None:
        print("Gagal membuka kamera.", file=sys.stderr)
        if platform.system() == "Darwin":
            print_camera_permission_help()
        else:
            print("Coba: python fist_detector.py --camera 1", file=sys.stderr)
        recognizer.close()
        sys.exit(1)

    print("Program jalan. Kepalkan tangan untuk memutar suara. Tekan 'q' untuk keluar.")

    was_fist = False
    frame_timestamp_ms = 0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            result = recognizer.recognize_for_video(mp_image, frame_timestamp_ms)
            frame_timestamp_ms += 33

            fist_now = is_closed_fist(result)

            if result.hand_landmarks:
                draw_hands(frame, result)

            if fist_now and not was_fist:
                if player.play():
                    draw_status(frame, "SEMANGAT! MP3 DIPUTAR", (0, 255, 0))
                else:
                    draw_status(frame, "KEPALAN! (tunggu cooldown)", (0, 200, 255))
            elif fist_now:
                draw_status(frame, "TANGAN MENGEPAL", (0, 255, 255))
            else:
                draw_status(frame, "Kepalkan tangan untuk suara", (200, 200, 200))

            was_fist = fist_now

            cv2.imshow("Fist Detector - tekan q untuk keluar", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        recognizer.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
