
import os
import json
import urllib.parse
import urllib.request
import subprocess
import shutil
import re

import edge_tts
import asyncio

API = os.environ.get("PIXABAY_API_KEY")
if not API:
    raise RuntimeError("PIXABAY_API_KEY is missing from GitHub Secrets")

W, H = 720, 1280
DURATION = 40
OUT = "brightatom_first_short.mp4"

os.makedirs("clips", exist_ok=True)
os.makedirs("work", exist_ok=True)


def run(cmd):
    subprocess.run(cmd, check=True)


def download_clip(query, output):
    params = urllib.parse.urlencode({
        "key": API,
        "q": query,
        "video_type": "film",
        "per_page": 20,
        "safesearch": "true"
    })

    url = "https://pixabay.com/api/videos/?" + params
    req = urllib.request.Request(
        url, headers={"User-Agent": "BrightAtomLab"}
    )

    with urllib.request.urlopen(req, timeout=40) as r:
        data = json.loads(r.read())

    hits = data.get("hits", [])
    if not hits:
        raise RuntimeError("No footage found: " + query)

    for hit in hits:
        videos = hit.get("videos", {})
        item = videos.get("large") or videos.get("medium")

        if not item:
            continue

        try:
            req = urllib.request.Request(
                item["url"],
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(req, timeout=90) as r:
                with open(output, "wb") as f:
                    shutil.copyfileobj(r, f)

            if os.path.getsize(output) > 10000:
                return

        except Exception:
            pass

    raise RuntimeError("Unable to download: " + query)


# Documentary footage searches
queries = [
    "banana fruit macro close up",
    "banana plantation tropical",
    "scientist laboratory research",
    "molecular science animation",
    "fresh bananas food close up"
]

for i, query in enumerate(queries):
    print("Downloading footage:", query)
    download_clip(query, f"clips/clip_{i}.mp4")


# Create five vertical scenes, eight seconds each
for i in range(5):
    run([
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-i", f"clips/clip_{i}.mp4",
        "-t", "8",
        "-an",
        "-vf",
        "scale=720:1280:force_original_aspect_ratio=increase,"
        "crop=720:1280,setsar=1,fps=24",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "22",
        f"work/scene_{i}.mp4"
    ])


# Join all scenes
with open("work/list.txt", "w") as f:
    for i in range(5):
        f.write(f"file 'scene_{i}.mp4'\n")

run([
    "ffmpeg", "-y",
    "-f", "concat",
    "-safe", "0",
    "-i", "work/list.txt",
    "-c", "copy",
    "work/base.mp4"
])


# Shorter narration for a 40-second video
script = (
    "Why are bananas slightly radioactive? "
    "They contain potassium, a mineral your body needs. "
    "A tiny part of natural potassium is potassium forty, "
    "an isotope that slowly releases energy as it changes. "
    "The amount in one banana is extremely small and "
    "completely normal. Many everyday foods contain "
    "naturally occurring radioactive elements. "
    "You also receive tiny amounts of natural background "
    "radiation from the world around you. "
    "So there is no need to worry. "
    "Your banana is still an ordinary fruit. "
    "Follow BrightAtom Lab for more surprising science!"
)


# Generate natural English narration
async def create_voice():
    voice = edge_tts.Communicate(
        script,
        voice="en-US-AriaNeural",
        rate="+5%",
        pitch="+0Hz"
    )
    await voice.save("work/voice.mp3")


asyncio.run(create_voice())


# Get actual voice duration
result = subprocess.run(
    [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        "work/voice.mp3"
    ],
    capture_output=True,
    text=True,
    check=True
)

voice_duration = float(result.stdout.strip())
print("Voice duration:", voice_duration)


# Create subtitles without WordBoundary
def stamp(seconds):
    ms = int(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


words = re.findall(r"\S+", script)
groups = [
    words[i:i + 5]
    for i in range(0, len(words), 5)
]

with open("work/subtitles.srt", "w", encoding="utf-8") as f:
    total_words = len(words)
    current_word = 0

    for index, group in enumerate(groups, start=1):
        start = voice_duration * current_word / total_words
        current_word += len(group)
        end = voice_duration * current_word / total_words

        f.write(
            f"{index}\n"
            f"{stamp(start)} --> {stamp(end)}\n"
            f"{' '.join(group)}\n\n"
        )

print("Subtitle file created successfully.")


# Modern documentary graphics and bottom subtitles
filter_graph = (
    "drawbox=x=0:y=0:w=iw:h=8:"
    "color=0x16C6E8@0.9:t=fill,"
    "drawbox=x=35:y=ih-235:w=iw-70:h=150:"
    "color=0x102B63@0.78:t=fill,"
    "drawbox=x=35:y=ih-235:w=7:h=150:"
    "color=0x16C6E8@1:t=fill,"
    "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
    "text='BRIGHTATOM LAB':fontcolor=0x16C6E8:fontsize=22:"
    "x=42:y=45,"
    "subtitles=work/subtitles.srt:"
    "force_style='FontName=DejaVu Sans,FontSize=23,"
    "Bold=1,PrimaryColour=&H00FFFFFF,"
    "OutlineColour=&H00102B63,BorderStyle=1,"
    "Outline=2,Shadow=1,Alignment=2,MarginV=110'"
)


# Render final 40-second video
run([
    "ffmpeg", "-y",
    "-i", "work/base.mp4",
    "-i", "work/voice.mp3",
    "-vf", filter_graph,
    "-t", str(DURATION),
    "-map", "0:v:0",
    "-map", "1:a:0",
    "-af", "apad=pad_dur=40",
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-crf", "22",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "128k",
    "-movflags", "+faststart",
    OUT
])

print("BRIGHTATOM LAB 40 SECOND VIDEO CREATED")
