from pathlib import Path

from .analyzer import GeneratedDoc
from .annotator import save_step_image
from .extractor import Keyframe


def build_markdown(
    doc: GeneratedDoc,
    keyframes: list[Keyframe],
    output_dir: Path,
    annotate: bool = True,
    filename: str = "README.md",
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = output_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    kf_map = {kf.index: kf for kf in keyframes}
    lines: list[str] = [
        f"# {doc.title}",
        "",
    ]

    if doc.summary:
        lines.extend([doc.summary, ""])

    lines.extend(["---", ""])

    for step in doc.steps:
        kf = kf_map.get(step.frame_index)
        if not kf:
            continue

        asset_name = f"step_{step.step_number:02d}.png"
        asset_path = assets_dir / asset_name

        save_step_image(
            source_image=kf.image_path,
            dest_image=asset_path,
            step_number=step.step_number,
            highlight=step.highlight,
            enable_annotations=annotate,
        )

        lines.append(f"## {step.step_number}. {step.title}")
        lines.append("")
        lines.append(step.instruction)
        lines.append("")
        if step.tip:
            lines.append(f"> 💡 {step.tip}")
            lines.append("")
        lines.append(f"![{step.title}](assets/{asset_name})")
        lines.append("")

    lines.append("---")
    lines.append("*Generated automatically by [Screen2Docs](https://github.com/yourusername/screen2docs)*")

    md_path = output_dir / filename
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path
