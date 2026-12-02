from collections import defaultdict
from pathlib import Path
import shutil
import subprocess
import time

import cv2
import torch
from ultralytics import YOLO

from src.counting import count_unique_fruits
from src.yield_estimation import estimate_yield


ROOT = Path(__file__).resolve().parent.parent

MODEL_PATH = ROOT / "models" / "best.pt"
VIDEO_PATH = ROOT / "data" / "videos" / "apple_video.mp4"
TRACKER_CONFIG = ROOT / "configs" / "custom_botsort.yaml"
OUTPUT_PATH = ROOT / "runs" / "apple_tracking.mp4"

# A tracker ID only counts as a real apple after it has been seen in
# at least this many frames. Higher = fewer false/duplicate counts,
# but very short-lived real apples may be missed.
MIN_FRAMES_PER_TRACK = 15

# Detections below this confidence are ignored.
CONFIDENCE = 0.4

# Frames wider than this are shrunk before tracking (big speed-up on 4K video).
MAX_WIDTH = 1280

# Use the GPU when available, otherwise fall back to the CPU.
USE_GPU = torch.cuda.is_available()
DEVICE = 0 if USE_GPU else "cpu"

# Load the model once, not on every request
model = YOLO(str(MODEL_PATH))


def _find_ffmpeg():
    """Return a path to ffmpeg, or None if it is not available."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def _make_browser_playable(raw_path: Path):
    """
    OpenCV writes 'mp4v' video, which Chrome/Edge/Firefox cannot play.
    Re-encode to H.264 so the <video> tag in the frontend works.
    Returns True if conversion worked.
    """
    ffmpeg = _find_ffmpeg()
    if ffmpeg is None:
        return False

    fixed_path = raw_path.with_name(raw_path.stem + "_h264.mp4")

    command = [
        ffmpeg, "-y",
        "-i", str(raw_path),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(fixed_path),
    ]

    try:
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        return False

    fixed_path.replace(raw_path)
    return True


def _output_size(width, height):
    """Shrink to MAX_WIDTH if needed. Sizes are kept even (required by H.264)."""
    if width > MAX_WIDTH:
        scale = MAX_WIDTH / width
        width = MAX_WIDTH
        height = int(height * scale)

    return width - (width % 2), height - (height % 2)


def track_fruits(video_path, output_path=None, average_weight=150):

    video_path = Path(video_path)

    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {video_path}")

    output_path = Path(output_path or OUTPUT_PATH)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    if width <= 0 or height <= 0:
        cap.release()
        raise ValueError("Invalid video dimensions")

    out_width, out_height = _output_size(width, height)

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps if fps > 0 else 30,
        (out_width, out_height),
    )

    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not create output video")

    # Use the custom tracker config if it exists, otherwise the built-in one
    tracker = str(TRACKER_CONFIG) if TRACKER_CONFIG.exists() else "botsort.yaml"

    # Reset any tracker state left from a previous video
    model.predictor = None

    frames_seen = defaultdict(int)   # track id -> number of frames seen
    frame_number = 0

    print(
        f"[tracking] {video_path.name}: {width}x{height} -> {out_width}x{out_height}, "
        f"device={DEVICE}",
        flush=True,
    )
    start = time.time()

    try:
        while True:
            success, frame = cap.read()

            if not success:
                break

            frame_number += 1

            # Shrink big frames before tracking
            if (frame.shape[1], frame.shape[0]) != (out_width, out_height):
                frame = cv2.resize(
                    frame, (out_width, out_height), interpolation=cv2.INTER_AREA
                )

            results = model.track(
                frame,
                persist=True,
                tracker=tracker,
                conf=CONFIDENCE,
                imgsz=640,
                device=DEVICE,
                half=USE_GPU,
                verbose=False,
            )

            result = results[0]

            if result.boxes is not None and result.boxes.id is not None:
                for track_id in result.boxes.id.int().cpu().tolist():
                    frames_seen[track_id] += 1

            running_count = count_unique_fruits(
                [tid for tid, seen in frames_seen.items() if seen >= MIN_FRAMES_PER_TRACK]
            )

            annotated = result.plot()

            cv2.putText(
                annotated,
                f"Apples counted: {running_count}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2,
            )

            writer.write(annotated)

            if frame_number % 20 == 0:
                speed = frame_number / (time.time() - start)
                print(f"[tracking] {frame_number} frames, {speed:.1f} fps", flush=True)

    finally:
        cap.release()
        writer.release()

    print(
        f"[tracking] tracking done in {time.time() - start:.1f}s, encoding video...",
        flush=True,
    )

    playable = _make_browser_playable(output_path)

    confirmed_ids = [
        tid for tid, seen in frames_seen.items()
        if seen >= MIN_FRAMES_PER_TRACK
    ]
    total_fruits = count_unique_fruits(confirmed_ids)
    total_yield = estimate_yield(total_fruits, average_weight)

    print(f"[tracking] finished: {total_fruits} apples counted", flush=True)

    return {
        "video_name": video_path.name,
        "frames_processed": frame_number,
        "unique_tracked_ids": len(frames_seen),
        "total_apples_counted": total_fruits,
        "average_apple_weight_grams": average_weight,
        "estimated_yield_kg": round(total_yield, 2),
        "browser_playable": playable,
        "output_video": str(output_path),
    }


if __name__ == "__main__":
    results = track_fruits(video_path=VIDEO_PATH, output_path=OUTPUT_PATH)
    print(results)