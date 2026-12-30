"""Produce a silent, captioned walkthrough from real browser-test captures."""

import os
import subprocess
from pathlib import Path

import imageio_ffmpeg as ff
from PIL import Image, ImageDraw, ImageFont

root = Path("reports/demo")
fontpath = os.environ.get("DEMO_FONT", "/System/Library/Fonts/Supplemental/Arial.ttf")
font = ImageFont.truetype(fontpath, 24)
label = ImageFont.truetype(fontpath, 16)
scenes = [
    (
        "live",
        7,
        "01   /   DECISION",
        "Run local Qwen. Check its reference, operator and limit against the signed agreement.",
    ),
    (
        "delta",
        8,
        "02   /   LENDER MATCH",
        "Delta requires 1.25×. Coverage is 1.20×. Confirm any applicable waiver.",
    ),
    (
        "lake",
        8,
        "02   /   LENDER MATCH",
        "Same cash flow, different lender. Lake requires 1.10×. This test passes.",
    ),
    (
        "base",
        5,
        "03   /   REPRICING",
        "Coverage starts at 1.300×. The contract requires at least 1.250×.",
    ),
    (
        "boundary",
        6,
        "03   /   REPRICING",
        "A 48 bp increase reaches the contractual minimum exactly.",
    ),
    (
        "review",
        6,
        "03   /   REPRICING",
        "At +50 bp, 1.248× falls short. The current result stays unchanged.",
    ),
    (
        "missing",
        8,
        "04   /   MISSING EVIDENCE",
        "Group accounts do not establish subsidiary coverage. Request the standalone records.",
    ),
    (
        "rejection",
        5,
        "05   /   VERIFICATION",
        "Qwen returned one of two limits. The lab blocks the calculation.",
    ),
    (
        "evaluation",
        7,
        "06   /   RELEASE",
        "Auto verified 25 of 30 fresh cases. Five need review, including two escalations.",
    ),
]
movie = "reports/walkthrough.mp4"
cmd = [
    ff.get_ffmpeg_exe(),
    "-loglevel",
    "error",
    "-y",
    "-f",
    "rawvideo",
    "-pix_fmt",
    "rgb24",
    "-s",
    "1360x1080",
    "-r",
    "1",
    "-i",
    "-",
    "-filter:v",
    "fps=24",
    "-c:v",
    "libx264",
    "-preset",
    "veryfast",
    "-crf",
    "17",
    "-pix_fmt",
    "yuv420p",
    "-movflags",
    "+faststart",
    movie,
]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for name, seconds, title, caption in scenes:
        frame = Image.new("RGB", (1360, 1080), "#102e40")
        shot = Image.open(root / (name + ".png"))
        assert shot.size == (1360, 960)
        frame.paste(shot, (0, 0))
        pen = ImageDraw.Draw(frame)
        pen.text((82, 978), title, font=label, fill="#8ee4d2")
        assert pen.textlength(caption, font=font) < 1220
        pen.text((82, 1010), caption, font=font, fill="white")
        pixels = frame.tobytes()
        for _ in range(seconds):
            proc.stdin.write(pixels)
    proc.stdin.close()
    assert proc.wait() == 0
assert sum(s[1] for s in scenes) == 60
print(ff.count_frames_and_secs(movie))
