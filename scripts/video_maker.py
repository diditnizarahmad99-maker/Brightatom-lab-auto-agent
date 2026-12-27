
import os
import subprocess

OUTPUT = "brightatom_first_short.mp4"

def run(command):
    subprocess.run(command, check=True)

# First BrightAtom Lab science video
scenes = [
    ("DID YOU KNOW?", 0, 7),
    ("BANANAS ARE NATURALLY RADIOACTIVE!", 7, 15),
    ("They contain a tiny amount of Potassium-40.", 15, 23),
    ("The radiation is extremely small.", 23, 30),
    ("SCIENCE IS AMAZING! FOLLOW BRIGHTATOM LAB", 30, 38),
]

narration = """
Did you know that bananas are naturally radioactive?
It sounds scary, but there is a simple scientific explanation.
Bananas contain potassium, and a tiny fraction of natural
potassium is a radioactive isotope called potassium forty.
The amount of radiation is extremely small.
It is a normal part of nature and not a health concern
when eating bananas.
Science is amazing. Follow BrightAtom Lab for more!
"""

with open("narration.txt", "w", encoding="utf-8") as f:
    f.write(narration)

# Generate English narration
run([
    "espeak-ng", "-v", "en-us", "-s", "145",
    "-f", "narration.txt", "-w", "voice.wav"
])

# Create timed text overlays
filters = []
for text, start, end in scenes:
    safe = text.replace("'", "\\'")
    filters.append(
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        f"text='{safe}':fontcolor=white:fontsize=65:"
        "x=(w-text_w)/2:y=(h-text_h)/2:"
        f"enable='between(t,{start},{end})'"
    )

video_filter = ",".join(filters)

# Render vertical YouTube Short
run([
    "ffmpeg", "-y",
    "-f", "lavfi", "-i",
    "color=c=0x102B63:s=1080x1920:r=30:d=40",
    "-i", "voice.wav",
    "-vf", video_filter,
    "-c:v", "libx264", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "128k",
    "-shortest", OUTPUT
])

print("SUCCESS! Video created:", OUTPUT)
