"""Generate a synthetic screen-recording-like video for smoke testing."""

import sys
from pathlib import Path

import cv2
import numpy as np

W, H = 1280, 720
FPS = 30


def draw_screen(state: int) -> np.ndarray:
    """Draw a simple fake UI in one of 4 states."""
    img = np.full((H, W, 3), 245, dtype=np.uint8)

    # Top bar
    cv2.rectangle(img, (0, 0), (W, 60), (40, 40, 40), -1)
    cv2.putText(img, f"Fake App - Screen {state + 1}", (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)

    # Sidebar
    cv2.rectangle(img, (0, 60), (260, H), (220, 220, 230), -1)

    # Content changes per state
    if state == 0:
        cv2.putText(img, "Dashboard", (300, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (60, 60, 60), 3)
        cv2.rectangle(img, (300, 200), (700, 320), (180, 200, 255), -1)
        cv2.putText(img, "Welcome!", (360, 270), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
    elif state == 1:
        cv2.putText(img, "Settings", (300, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (60, 60, 60), 3)
        # A fake "button" the user would click
        cv2.rectangle(img, (300, 380), (560, 450), (60, 160, 60), -1)
        cv2.putText(img, "Save", (380, 430), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
    elif state == 2:
        cv2.putText(img, "Profile", (300, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (60, 60, 60), 3)
        cv2.circle(img, (400, 350), 80, (255, 180, 120), -1)
        cv2.rectangle(img, (550, 300), (900, 400), (255, 255, 255), 3)
        cv2.putText(img, "user@example.com", (570, 360),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (80, 80, 80), 2)
    else:
        cv2.putText(img, "Done!", (300, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (60, 60, 60), 3)
        cv2.putText(img, "All changes saved.", (300, 260),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 140, 0), 2)

    return img


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "test_recording.mp4")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out), fourcc, FPS, (W, H))

    states = 4
    hold_seconds = 2.0       # settled time per state
    transition_seconds = 0.5  # animated transition between states

    for state in range(states):
        # Transition (animated: crossfade-ish via gradual blend)
        if state > 0:
            prev = draw_screen(state - 1)
            curr = draw_screen(state)
            t_frames = int(FPS * transition_seconds)
            for i in range(t_frames):
                alpha = (i + 1) / t_frames
                frame = cv2.addWeighted(prev, 1 - alpha, curr, alpha, 0)
                writer.write(frame)

        # Hold settled
        settled = draw_screen(state)
        for _ in range(int(FPS * hold_seconds)):
            writer.write(settled)

    writer.release()
    print(f"Wrote {out} ({states} states, ~{(states * hold_seconds + (states - 1) * transition_seconds):.1f}s)")


if __name__ == "__main__":
    main()
