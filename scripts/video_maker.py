
import os, json, urllib.parse, urllib.request
import subprocess, asyncio, shutil, textwrap
import edge_tts

API = os.environ["PIXABAY_API_KEY"]
W, H, FPS, DURATION = 720, 1280, 24, 40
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
        raise RuntimeError("No footage: " + query)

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

# Five documentary footage scenes
queries = [
    "banana fruit macro close up",
    "banana plantation tropical",
    "scientist laboratory research",
    "molecular science animation",
    "fresh bananas food close up"
]

for i, q in enumerate(queries):
    download_clip(q, f"clips/clip_{i}.mp4")

# Make five vertical scenes, eight seconds each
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

# Concatenate scenes
with open("work/list.txt", "w") as f:
    for i in range(5):
        f.write(f"file 'scene_{i}.mp4'\n")

run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0",
    "-i", "work/list.txt", "-c", "copy",
    "work/base.mp4"
])

# Narration script, paced for 40 seconds
script = (
    "Have you ever wondered why bananas are radioactive? "
    "It sounds surprising, but it is completely natural. "
    "Bananas contain potassium, an essential element found "
    "in many foods. A tiny fraction of natural potassium "
    "is an isotope called potassium forty. "
    "Potassium forty is radioactive, which means its atoms "
    "can naturally release energy as they change. "
    "But here is the important part. The amount in a banana "
    "is extremely small. It is a normal feature of nature, "
    "not a reason to avoid this fruit. "
    "Even an everyday banana has a fascinating story. "
    "Follow BrightAtom Lab for more science made simple!"
)

async def create_voice():
    voice = edge_tts.Communicate(
        script,
        voice="en-US-AriaNeural",
        rate="-8%",
        pitch="+0Hz"
    )
    await voice.save("work/voice.mp3")

asyncio.run(create_voice())

# Get exact word timings from generated narration
async def get_subtitles():
    communicate = edge_tts.Communicate(
        script,
        voice="en-US-AriaNeural",
        rate="-8%",
        pitch="+0Hz"
    )
    with open("work/subtitles.srt", "w", encoding="utf-8") as f:
        index = 1
        words = []
        start = None
        end = None

        async for event in communicate.stream():
            if event["type"] == "WordBoundary":
                offset = event["offset"] / 10000000
                duration = event["duration"] / 10000000
                word = event["text"].strip()

                if not word:
                    continue

                if start is None:
                    start = offset
                end = offset + duration
                words.append(word)

                if len(words) >= 6:
                    f.write(
                        f"{index}\n"
                        f"{stamp(start)} --> {stamp(end)}\n"
                        f"{' '.join(words)}\n\n"
                    )
                    index += 1
                    words = []
                    start = None
                    end = None

        if words:
            f.write(
                f"{index}\n"
                f"{stamp(start)} --> {stamp(end)}\n"
                f"{' '.join(words)}\n\n"
            )

def stamp(seconds):
    ms = int(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

asyncio.run(get_subtitles())

# Motion graphics overlay and modern subtitles
filter_graph = (
    "drawbox=x=0:y=0:w=iw:h=8:color=0x16C6E8@0.9:t=fill,"
    "drawbox=x=35:y=ih-230:w=iw-70:h=145:"
    "color=0x102B63@0.78:t=fill,"
    "drawbox=x=35:y=ih-230:w=7:h=145:"
    "color=0x16C6E8@1:t=fill,"
    "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
    "text='BRIGHTATOM LAB':fontcolor=0x16C6E8:fontsize=22:"
    "x=42:y=45,"
    "subtitles=work/subtitles.srt:"
    "force_style='FontName=DejaVu Sans,FontSize=20,"
    "Bold=1,PrimaryColour=&H00FFFFFF,"
    "OutlineColour=&H00102B63,BorderStyle=1,"
    "Outline=2,Shadow=1,Alignment=2,MarginV=155'"
)

# Exact 40-second timeline; pad video if voice is shorter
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
