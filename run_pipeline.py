import argparse
import json
import math
import textwrap
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List

import yaml
from pptx import Presentation
from pptx.util import Inches


DEFAULT_SPEC = """Create one single ultra-high-resolution professional medical lecture slide image in English using GPT Image 0.2 at the highest available quality.
Design it as a 16:9 lecture-hall-readable slide with very large text, high contrast, dark navy title bar, white content panels, concise bullets, and clean medical infographic structure.
Prioritize clarity, clinical accuracy, key exam-relevant points, warnings, contraindications, monitoring, and practical prescribing pearls.
If content is crowded, simplify or split into additional slides instead of shrinking text.
No watermark, no tiny text, no clutter.
"""


@dataclass
class SlideUnit:
    index: int
    title: str
    content: str


class MockImageGenerator:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height

    def generate(self, prompt: str, output_path: Path) -> None:
        # Placeholder image bytes (simple SVG saved as .png placeholder text file for portability)
        output_path.write_text(
            f"MOCK IMAGE PLACEHOLDER\nSize: {self.width}x{self.height}\n\nPrompt:\n{prompt}\n",
            encoding="utf-8",
        )


def read_text_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8")
    raise ValueError(
        f"Unsupported file type '{suffix}' in this baseline build. Use .txt/.md or extend parser for pdf/docx/pptx."
    )


def plan_slides(content: str, words_per_slide: int) -> List[SlideUnit]:
    words = content.split()
    total_words = len(words)
    slide_count = max(1, math.ceil(total_words / words_per_slide))
    chunk_size = max(1, math.ceil(total_words / slide_count))

    slides: List[SlideUnit] = []
    for i in range(slide_count):
        chunk = words[i * chunk_size : (i + 1) * chunk_size]
        body = " ".join(chunk)
        title = f"Medical Lecture Slide {i+1}"
        slides.append(SlideUnit(index=i + 1, title=title, content=body))
    return slides


def build_prompt(slide: SlideUnit) -> str:
    bullets = "\n".join(f"- {line}" for line in textwrap.wrap(slide.content, width=90)[:8])
    return (
        f"Slide title: {slide.title}\n"
        f"{DEFAULT_SPEC}\n"
        "Organize into clear educational sections with concise, high-yield bullets.\n"
        "Use selective color emphasis for warnings (red), benefits (green), key terms (dark blue), practical cautions (dark orange).\n"
        "Include relevant professional medical icons and one small section visual where appropriate.\n"
        "Content to include:\n"
        f"{bullets}\n"
    )


def build_ppt(image_paths: List[Path], output_ppt: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    for image_path in image_paths:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        # If real image is not available (mock text file), add text box placeholder.
        if image_path.suffix.lower() in {".png", ".jpg", ".jpeg"} and image_path.exists():
            try:
                slide.shapes.add_picture(str(image_path), 0, 0, width=prs.slide_width, height=prs.slide_height)
            except Exception:
                tx = slide.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(12), Inches(6.5)).text_frame
                tx.text = f"Placeholder for generated image: {image_path.name}"
        else:
            tx = slide.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(12), Inches(6.5)).text_frame
            tx.text = f"Placeholder for generated image: {image_path.name}"

    prs.save(output_ppt)


def notify(mode: str, message: str) -> None:
    if mode == "console":
        print(message)


def main() -> None:
    parser = argparse.ArgumentParser(description="Medical lecture auto-slides workflow")
    parser.add_argument("--input", required=True, help="Path to lecture file")
    parser.add_argument("--course", default="medical_lecture", help="Course/job name")
    args = parser.parse_args()

    cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    lecture_path = Path(args.input)
    content = read_text_file(lecture_path)

    job_name = args.course.strip().lower().replace(" ", "_")
    root = Path("outputs") / job_name
    prompts_dir = root / "prompts"
    images_dir = root / "images"
    ppt_dir = root / "ppt"
    for d in (prompts_dir, images_dir, ppt_dir):
        d.mkdir(parents=True, exist_ok=True)

    slides = plan_slides(content, cfg["workflow"]["words_per_slide"])
    generator = MockImageGenerator(cfg["image_generation"]["width"], cfg["image_generation"]["height"])

    image_paths: List[Path] = []
    for slide in slides:
        prompt = build_prompt(slide)
        prompt_path = prompts_dir / f"slide_{slide.index:02d}.txt"
        prompt_path.write_text(prompt, encoding="utf-8")

        image_path = images_dir / f"slide_{slide.index:02d}.png"
        generator.generate(prompt, image_path)
        image_paths.append(image_path)

    output_ppt = ppt_dir / f"{job_name}.pptx"
    build_ppt(image_paths, output_ppt)

    report = {
        "job": job_name,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "input_file": str(lecture_path),
        "slide_count": len(slides),
        "output_pptx": str(output_ppt),
    }
    (root / "run_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    notify(cfg["notification"]["mode"], f"Workflow completed: {output_ppt} ({len(slides)} slides)")


if __name__ == "__main__":
    main()
