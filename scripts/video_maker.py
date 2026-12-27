
import os
import json
import urllib.parse
import urllib.request
import subprocess
import asyncio
import glob
import shutil
import edge_tts

API_KEY = os.environ.get("PIXABAY_API_KEY")
OUTPUT = "brightatom_first_short.mp4"

if not API_KEY:
    raise RuntimeError("PIXABAY_API_KEY is missing!")

os.makedirs("clips", exist_ok=True)
os.makedirs("work", exist_ok=True)

def run(command):
    subprocess.run(command, check=True)

def get_footage(query, filename):
    params = urllib.parse.urlencode({
        "key": API_KEY,
        "q": query,
        "video_type": "film",
        "per_page": 10,
        "safesearch": "true"
    })

    url = "https://pixabay.com/api/videos/?" + params
    req = urllib.request.Request(
        url, headers={"User-Agent": "BrightAtomLab/1.0"}
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    hits = data.get("hits", [])
    if not hits:
        raise RuntimeError("No Pixabay footage found for: " + query)

    for hit in hits:
        video = hit.get("videos", {})
        item = video.get("large") or video.get("medium")
        if not item or not item.get("url"):
            continue

        try:
            request = urllib.request.Request(
                item["url"],
                headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(request, timeout=60) as r:
                with open(filename, "wb") as f:
                    shutil.copyfileobj(r, f)

            if os.path.getsize(filename) > 10000:
                print("Downloaded:", query)
                return
        except Exception as e:
            print("Trying another clip:", e)

    raise RuntimeError("Could not download footage: " + query)

# Real footage searches
searches = [
    "banana fruit close up",
    "banana plantation",
    "scientific laboratory",
    "fruit potassium"
]

for i, query in enumerate(searches):
    get_footage(query, f"clips/clip_{i}.mp4")

# Prepare vertical footage
for i in range(len(searches)):
    run([
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-i", f"clips/clip_{i}.mp4",
        "-t", "8",
        "-an",
        "-vf",
        "scale=720:1280:force_original_aspect_ratio=increase,"
        "crop=720:1280,fps=24,setsar=1",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        f"work/scene_{i}.mp4"
    ])

# Join scenes
with open("work/list.txt", "w") as f:
    for i in range(len(searches)):
        f.write(f"file 'scene_{i}.mp4'\n")

run([
    "ffmpeg", "-y",
    "-f", "concat", "-safe", "0",
    "-i", "work/list.txt",
    "-c", "copy",
    "work/video.mp4"
])

# Natural English narration
script = (
    "Did you know bananas are naturally radioactive? "
    "They contain potassium, and a tiny fraction of it "
    "is a natural isotope called potassium forty. "
    "This isotope is radioactive, but the amount in a banana "
    "is extremely small. It is a normal part of nature. "
    "So there is no reason to fear eating bananas. "
    "Science is everywhere!"
)

async def make_voice():
    voice = edge_tts.Communicate(
        script,
        voice="en-US-AriaNeural",
        rate="+0%",
        pitch="+0Hz"
    )
    await voice.save("work/voice.mp3")

asyncio.run(make_voice())

# English subtitles
subtitles = """1
00:00:00,000 --> 00:00:05,000
Did you know bananas are naturally radioactive?

2
00:00:05,000 --> 00:00:10,000
They contain potassium, including a tiny fraction
of a natural isotope called potassium forty.

3
00:00:10,000 --> 00:00:16,000
This isotope is radioactive, but the amount
in a banana is extremely small.

4
00:00:16,000 --> 00:00:22,000
It is a normal part of nature.
There is no reason to fear eating bananas.

5
00:00:22,000 --> 00:00:26,000
Science is everywhere!
Follow BrightAtom Lab for more.
"""

with open("work/subtitles.srt", "w", encoding="utf-8") as f:
    f.write(subtitles)

# Final video with narration and subtitles
run([
    "ffmpeg", "-y",
    "-i", "work/video.mp4",
    "-i", "work/voice.mp3",
    "-vf",
    "subtitles=work/subtitles.srt:"
    "force_style='FontName=DejaVu Sans,FontSize=18,"
    "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
    "BorderStyle=1,Outline=2,Alignment=2,MarginV=100'",
    "-map", "0:v:0",
    "-map", "1:a:0",
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-crf", "23",
    "-c:a", "aac",
    "-shortest",
    "-movflags", "+faststart",
    OUTPUT
])

print("REAL FOOTAGE VIDEO CREATED:", OUTPUT)
