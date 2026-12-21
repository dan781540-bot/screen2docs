from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .analyzer import HighlightBox


ACCENT_COLOR = (255, 59, 48, 255)       # Ярко-красный (#FF3B30)
FILL_COLOR = (255, 59, 48, 28)          # Легкая полупрозрачная подсветка
TEXT_COLOR = (255, 255, 255, 255)


def save_step_image(
    source_image: Path,
    dest_image: Path,
    step_number: int,
    highlight: HighlightBox | None = None,
    enable_annotations: bool = True,
) -> None:
    dest_image.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(source_image) as base_img:
        img = base_img.convert("RGBA")

        if enable_annotations and highlight is not None:
            w, h = img.size
            pad = 8
            px1 = max(0, int(highlight.x1 / 1000 * w) - pad)
            py1 = max(0, int(highlight.y1 / 1000 * h) - pad)
            px2 = min(w, int(highlight.x2 / 1000 * w) + pad)
            py2 = min(h, int(highlight.y2 / 1000 * h) + pad)

            overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            stroke = max(3, int(min(w, h) * 0.004))
            draw.rounded_rectangle(
                [px1, py1, px2, py2],
                radius=10,
                fill=FILL_COLOR,
                outline=ACCENT_COLOR,
                width=stroke,
            )

            # Рисуем круглый бейдж с номером шага в левом верхнем углу рамки
            badge_r = max(14, int(min(w, h) * 0.018))
            bx = max(badge_r + 2, px1)
            by = max(badge_r + 2, py1)
            draw.ellipse(
                [bx - badge_r, by - badge_r, bx + badge_r, by + badge_r],
                fill=ACCENT_COLOR,
            )

            label = str(step_number)
            try:
                font = ImageFont.load_default(size=int(badge_r * 1.2))
            except TypeError:
                font = ImageFont.load_default()

            bbox = draw.textbbox((0, 0), label, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text(
                (bx - tw / 2, by - th / 2 - bbox[1] / 2),
                label,
                fill=TEXT_COLOR,
                font=font,
            )

            img = Image.alpha_composite(img, overlay)

        img.convert("RGB").save(dest_image, format="PNG", optimize=True)
