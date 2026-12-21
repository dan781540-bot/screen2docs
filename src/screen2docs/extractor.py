from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass
class Keyframe:
    index: int
    timestamp: float
    image_path: Path
    change_score: float


def _calc_diff(gray1: np.ndarray, gray2: np.ndarray) -> float:
    """Доля изменившихся пикселей между двумя кадрами (0.0 - 1.0)."""
    delta = cv2.absdiff(gray1, gray2)
    _, thresh = cv2.threshold(delta, 25, 255, cv2.THRESH_BINARY)
    return float(np.count_nonzero(thresh)) / thresh.size


def _to_small_gray(frame: np.ndarray) -> np.ndarray:
    resized = cv2.resize(frame, (640, 360), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(gray, (5, 5), 0)


def extract_keyframes(
    video_path: Path,
    temp_dir: Path,
    diff_threshold: float = 0.008,
    settle_threshold: float = 0.002,
    sample_interval: float = 0.25,
    min_step_interval: float = 0.8,
    max_frames: int = 25,
) -> list[Keyframe]:
    """
    Извлекает ключевые кадры из записи экрана, дожидаясь завершения анимаций/скролла.
    """
    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step_frames = max(1, int(fps * sample_interval))
    temp_dir.mkdir(parents=True, exist_ok=True)

    candidates: list[tuple[float, np.ndarray, float]] = []
    prev_gray: np.ndarray | None = None
    last_saved_gray: np.ndarray | None = None
    last_saved_time: float = -999.0
    last_valid_frame: tuple[float, np.ndarray, np.ndarray] | None = None

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % step_frames == 0:
            timestamp = frame_idx / fps
            curr_gray = _to_small_gray(frame)

            if prev_gray is None:
                # Сохраняем стартовое состояние экрана
                candidates.append((timestamp, frame.copy(), 1.0))
                last_saved_gray = curr_gray
                last_saved_time = timestamp
            else:
                motion = _calc_diff(curr_gray, prev_gray)
                change_from_saved = _calc_diff(curr_gray, last_saved_gray)

                # Экран стабилизировался (анимация закончилась), но состояние новое
                is_settled = motion <= settle_threshold
                is_changed = change_from_saved >= diff_threshold
                enough_time = (timestamp - last_saved_time) >= min_step_interval

                if is_settled and is_changed and enough_time:
                    candidates.append((timestamp, frame.copy(), change_from_saved))
                    last_saved_gray = curr_gray
                    last_saved_time = timestamp

            prev_gray = curr_gray
            last_valid_frame = (timestamp, frame.copy(), curr_gray)

        frame_idx += 1

    cap.release()

    # Проверяем самый последний кадр видео, чтобы не потерять финальный результат
    if last_valid_frame is not None and last_saved_gray is not None:
        end_time, end_frame, end_gray = last_valid_frame
        end_diff = _calc_diff(end_gray, last_saved_gray)
        if end_diff >= diff_threshold:
            candidates.append((end_time, end_frame, end_diff))

    # Если видео очень длинное — оставляем первый, последний и самые значимые переходы
    if len(candidates) > max_frames:
        middle = candidates[1:-1]
        middle_top = sorted(middle, key=lambda x: x[2], reverse=True)[: max_frames - 2]
        middle_sorted = sorted(middle_top, key=lambda x: x[0])
        candidates = [candidates[0], *middle_sorted, candidates[-1]]

    keyframes: list[Keyframe] = []

    for idx, (ts, img, score) in enumerate(candidates):
        out_path = temp_dir / f"raw_frame_{idx:03d}.png"
        cv2.imwrite(str(out_path), img)
        keyframes.append(Keyframe(index=idx, timestamp=ts, image_path=out_path, change_score=score))

    return keyframes
