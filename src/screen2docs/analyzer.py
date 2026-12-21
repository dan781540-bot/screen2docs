import base64
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

from openai import OpenAI
from PIL import Image

from .extractor import Keyframe


@dataclass
class HighlightBox:
    x1: int  # 0..1000
    y1: int  # 0..1000
    x2: int  # 0..1000
    y2: int  # 0..1000


@dataclass
class DocStep:
    step_number: int
    frame_index: int
    title: str
    instruction: str
    tip: str | None = None
    highlight: HighlightBox | None = None


@dataclass
class GeneratedDoc:
    title: str
    summary: str
    steps: list[DocStep]


SYSTEM_PROMPT = """You are an expert technical writer creating step-by-step documentation from a screen recording.
You will receive chronological candidate frames from a UI recording.

Your job:
1. Understand the overall workflow demonstrated by the user.
2. Filter out redundant, blurry, or meaningless intermediate frames. Keep ONLY frames that represent clear, distinct steps.
3. Write clear, concise, actionable instructions in the requested language: "{language}".
4. Optionally provide a `highlight_box` around the specific button, input field, or UI area relevant to that step using normalized coordinates from 0 to 1000 (where 0,0 is top-left and 1000,1000 is bottom-right). Set `highlight_box` to null if the whole screen is the focus.

Respond STRICTLY with valid JSON matching this schema:
{{
  "title": "Clear action-oriented guide title",
  "summary": "1-2 sentences explaining what this guide covers.",
  "steps": [
    {{
      "frame_index": 0,
      "title": "Short step heading",
      "instruction": "Clear markdown instruction explaining what to click or type.",
      "tip": "Optional short note/warning, or null",
      "highlight_box": {{"x1": 120, "y1": 45, "x2": 240, "y2": 90}}
    }}
  ]
}}"""


def _encode_resized_jpeg(image_path: Path, max_width: int = 1280) -> str:
    """Сжимает кадр для экономии токенов без потери читаемости текста UI."""
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        if img.width > max_width:
            ratio = max_width / img.width
            img = img.resize((max_width, int(img.height * ratio)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode("utf-8")


def _extract_json(raw_text: str) -> dict:
    """Надежный парсер JSON (на случай если локальная LLM обернет ответ в ```json)."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


def _parse_box(raw_box: dict | None) -> HighlightBox | None:
    if not isinstance(raw_box, dict):
        return None
    try:
        x1, y1 = int(raw_box["x1"]), int(raw_box["y1"])
        x2, y2 = int(raw_box["x2"]), int(raw_box["y2"])
        if 0 <= x1 < x2 <= 1000 and 0 <= y1 < y2 <= 1000:
            # Отбрасываем рамки, если модель обвела почти весь экран (>75% площади)
            if (x2 - x1) * (y2 - y1) < 750_000:
                return HighlightBox(x1=x1, y1=y1, x2=x2, y2=y2)
    except (KeyError, TypeError, ValueError):
        pass
    return None


def analyze_frames(
    keyframes: list[Keyframe],
    model: str,
    api_key: str,
    base_url: str | None = None,
    language: str = "ru",
    context_hint: str | None = None,
) -> GeneratedDoc:
    client = OpenAI(api_key=api_key, base_url=base_url)

    intro_text = f"Generate documentation in language '{language}'."
    if context_hint:
        intro_text += f"\nAdditional user context about this recording: {context_hint}"

    user_content: list[dict] = [{"type": "text", "text": intro_text}]

    for kf in keyframes:
        b64 = _encode_resized_jpeg(kf.image_path)
        user_content.append(
            {"type": "text", "text": f"--- Candidate Frame {kf.index} (time: {kf.timestamp:.1f}s) ---"}
        )
        user_content.append(
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
        )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT.format(language=language)},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
    )

    raw_output = response.choices[0].message.content or "{}"
    data = _extract_json(raw_output)

    valid_indices = {kf.index for kf in keyframes}
    steps: list[DocStep] = []

    for idx, item in enumerate(data.get("steps", []), start=1):
        f_idx = int(item.get("frame_index", 0))
        if f_idx not in valid_indices:
            continue
        steps.append(
            DocStep(
                step_number=idx,
                frame_index=f_idx,
                title=item.get("title", f"Step {idx}"),
                instruction=item.get("instruction", ""),
                tip=item.get("tip") or None,
                highlight=_parse_box(item.get("highlight_box")),
            )
        )

    return GeneratedDoc(
        title=data.get("title", "How-To Guide"),
        summary=data.get("summary", ""),
        steps=steps,
    )
