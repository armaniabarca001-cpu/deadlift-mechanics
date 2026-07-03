import os
import subprocess
import tempfile

import cv2
import mediapipe as mp

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils

MAX_DURATION_SECONDS = 20
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024
NUM_ANALYSIS_FRAMES = 8
ANALYSIS_FRAME_WIDTH = 768


class VideoTooLongError(Exception):
    pass


def process_video(input_path: str) -> tuple[str, list[bytes]]:
    """Runs pose estimation over the video, writing a skeleton-overlay MP4.

    Returns (output_video_path, sampled_frame_jpegs) - the sampled frames are
    evenly spaced, non-overlaid JPEGs for the Claude form analysis call.
    """
    cap = cv2.VideoCapture(input_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    duration = frame_count / fps if fps else 0
    if duration > MAX_DURATION_SECONDS:
        cap.release()
        raise VideoTooLongError(
            f"Video is {duration:.1f}s long; max is {MAX_DURATION_SECONDS}s for this MVP."
        )

    sample_indices = _sample_indices(frame_count, NUM_ANALYSIS_FRAMES)

    raw_output_fd, raw_output_path = tempfile.mkstemp(suffix=".mp4")
    os.close(raw_output_fd)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(raw_output_path, fourcc, fps, (width, height))

    sampled_frames: list[bytes] = []

    with mp_pose.Pose(static_image_mode=False) as pose:
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            if idx in sample_indices:
                resized = _resize_frame(frame, ANALYSIS_FRAME_WIDTH)
                ok_enc, buf = cv2.imencode(".jpg", resized)
                if ok_enc:
                    sampled_frames.append(buf.tobytes())

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = pose.process(rgb)
            if result.pose_landmarks:
                mp_drawing.draw_landmarks(
                    frame, result.pose_landmarks, mp_pose.POSE_CONNECTIONS
                )
            writer.write(frame)
            idx += 1

    cap.release()
    writer.release()

    final_output_path = _reencode_h264(raw_output_path)
    os.remove(raw_output_path)

    return final_output_path, sampled_frames


def _sample_indices(frame_count: int, n: int) -> set[int]:
    if frame_count <= 1:
        return {0}
    n = min(n, frame_count)
    return {round(i * (frame_count - 1) / (n - 1)) for i in range(n)}


def _resize_frame(frame, target_width: int):
    h, w = frame.shape[:2]
    if w <= target_width:
        return frame
    scale = target_width / w
    return cv2.resize(frame, (target_width, int(h * scale)))


def _reencode_h264(input_path: str) -> str:
    output_fd, output_path = tempfile.mkstemp(suffix=".mp4")
    os.close(output_fd)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", input_path,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            output_path,
        ],
        check=True,
        capture_output=True,
    )
    return output_path
