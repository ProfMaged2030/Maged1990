# MedLecture AutoSlides Workflow

Reusable workflow to convert medical lecture content into image-based slide decks:

1. Read lecture file (`.txt`, `.md`, `.pdf`, `.docx`, `.pptx`).
2. Plan number of slides automatically based on content size.
3. Generate GPT Image 0.2-ready prompts using a strict medical slide template.
4. Generate slide images sequentially (slide 1, then slide 2, ...).
5. Assemble all images into a 16:9 PowerPoint file.
6. Send completion notification (console / email webhook placeholder).

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_pipeline.py --input samples/sample_lecture.txt --course "Clinical Pharmacology"
```

## Output structure

- `outputs/<job_name>/prompts/`
- `outputs/<job_name>/images/`
- `outputs/<job_name>/ppt/<job_name>.pptx`
- `outputs/<job_name>/run_report.json`

## Configuration

Use `config.yaml` to set:
- `words_per_slide`
- design and prompt defaults
- image generation provider mode (`mock` by default)
- notification behavior

> Note: image generation function is provider-adapter ready. Replace `MockImageGenerator` with your real GPT Image client implementation and keep the same interface.
