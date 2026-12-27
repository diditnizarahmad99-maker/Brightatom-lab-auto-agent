
import os
import math
import asyncio
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import edge_tts

W, H = 720, 1280
FPS = 15
DURATION = 30
OUT = "brightatom_first_short.mp4"

BLUE = (10, 25, 65)
CYAN = (25, 205, 240)
YELLOW = (255, 200, 45)
WHITE = (255, 255, 255)

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BIG = ImageFont.truetype(FONT, 66)
MID = ImageFont.truetype(FONT, 42)
SMALL = ImageFont.truetype(FONT, 29)

os.makedirs("frames", exist_ok=True)

def run(cmd):
    subprocess.run(cmd, check=True)

def make_background():
    im = Image.new("RGB", (W, H))
    p = im.load()
    for y in range(H):
        for x in range(W):
            glow = max(0, 1 - math.sqrt(
                ((x-360)/650)**2 + ((y-480)/950)**2
            ))
            p[x, y] = (
                int(BLUE[0] + glow*5),
                int(BLUE[1] + glow*25),
                int(BLUE[2] + glow*65)
            )
    return im

BG = make_background()

def centered(d, text, y, font, color=WHITE):
    b = d.textbbox((0, 0), text, font=font)
    d.text(((W-(b[2]-b[0]))/2, y), text,
           font=font, fill=color, stroke_width=1,
           stroke_fill=(5, 15, 40))

def banana(d, x, y, scale, t):
    # Curved stylized banana
    pts = [
        (x, y+40*scale),
        (x+35*scale, y-20*scale),
        (x+100*scale, y-45*scale),
        (x+180*scale, y-20*scale),
        (x+230*scale, y+35*scale),
        (x+175*scale, y+5*scale),
        (x+105*scale, y+15*scale),
        (x+45*scale, y+75*scale)
    ]
    d.polygon(pts, fill=YELLOW)
    d.line(pts, fill=(255, 230, 130), width=7)
    d.ellipse((x-8, y+30*scale, x+15, y+55*scale),
              fill=(90, 55, 25))
    d.ellipse((x+218*scale, y+25*scale,
               x+242*scale, y+48*scale),
              fill=(100, 60, 30))

def atom(d, cx, cy, t, scale=1):
    for phase in [0, 60, 120]:
        a = math.radians(phase)
        rx, ry = 190*scale, 85*scale
        points = []
        for i in range(100):
            q = i*math.pi*2/99
            px = rx*math.cos(q)
            py = ry*math.sin(q)
            X = cx + px*math.cos(a) - py*math.sin(a)
            Y = cy + px*math.sin(a) + py*math.cos(a)
            points.append((X, Y))
        d.line(points, fill=CYAN, width=5)

    d.ellipse((cx-28*scale, cy-28*scale,
               cx+28*scale, cy+28*scale),
              fill=YELLOW)

    for phase in [0, 2.1, 4.2]:
        a = t*2 + phase
        ex = cx + 190*scale*math.cos(a)
        ey = cy + 85*scale*math.sin(a)
        d.ellipse((ex-13, ey-13, ex+13, ey+13),
                  fill=WHITE)

def particle_field(d, t):
    for i in range(45):
        x = (i*137 + int(t*35)) % W
        y = (i*251) % H
        r = 2 + (i % 3)
        d.ellipse((x-r, y-r, x+r, y+r),
                  fill=(35, 110, 170))

def scene(frame):
    t = frame/FPS
    img = BG.copy()
    d = ImageDraw.Draw(img)

    particle_field(d, t)

    if t < 6:
        centered(d, "DID YOU KNOW?", 160, MID, CYAN)
        banana(d, 205, 480, 1.3, t)
        centered(d, "BANANAS EMIT", 850, MID)
        centered(d, "TINY AMOUNTS OF", 910, MID)
        centered(d, "NATURAL RADIATION", 970, MID, YELLOW)

    elif t < 15:
        centered(d, "NATURALLY", 150, MID)
        centered(d, "RADIOACTIVE!", 220, BIG, YELLOW)
        banana(d, 235, 420, 1.0, t)
        atom(d, 360, 830, t, 0.85)
        centered(d, "BUT WHY?", 1090, MID, CYAN)

    elif t < 24:
        centered(d, "MEET POTASSIUM-40", 160, MID, YELLOW)
        atom(d, 360, 510, t, 1.0)
        centered(d, "A NATURAL ISOTOPE", 820, MID)
        centered(d, "FOUND IN POTASSIUM", 890, MID)
        centered(d, "IN OUR FOOD", 960, MID, CYAN)

    else:
        centered(d, "NOTHING TO FEAR", 230, MID, CYAN)
        centered(d, "IT'S NATURAL", 330, BIG, YELLOW)
        atom(d, 360, 680, t, 0.65)
        centered(d, "SCIENCE IS AMAZING!", 1000, MID)
        centered(d, "BRIGHTATOM LAB", 1080, SMALL, CYAN)
        centered(d, "FOLLOW FOR MORE", 1140, SMALL)

    return img

async def create_voice():
    text = (
        "Did you know bananas are naturally radioactive? "
        "They contain potassium, including a tiny amount "
        "of a natural isotope called potassium forty. "
        "This isotope produces a very small amount of radiation. "
        "It is a normal part of nature. "
        "So there is no need to fear your banana. "
        "Follow BrightAtom Lab for more surprising science!"
    )

    communicate = edge_tts.Communicate(
        text,
        voice="en-US-AriaNeural",
        rate="+5%",
        pitch="+0Hz"
    )
    await communicate.save("voice.mp3")

asyncio.run(create_voice())

total = DURATION * FPS

for frame in range(total):
    img = scene(frame)
    img.save(f"frames/frame_{frame:04d}.jpg",
             quality=85, optimize=True)

run([
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", "frames/frame_%04d.jpg",
    "-i", "voice.mp3",
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-crf", "24",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-shortest",
    OUT
])

print("BRIGHTATOM LAB VIDEO 2 CREATED")
