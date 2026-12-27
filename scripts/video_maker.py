
import subprocess
import os
import math
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 360, 640, 12
DURATION = 30
OUT = "brightatom_first_short.mp4"

BLUE = (16, 43, 99)
CYAN = (22, 198, 232)
YELLOW = (255, 198, 41)
WHITE = (255, 255, 255)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font_big = ImageFont.truetype(FONT_PATH, 30)
font_mid = ImageFont.truetype(FONT_PATH, 19)
font_small = ImageFont.truetype(FONT_PATH, 15)

os.makedirs("frames", exist_ok=True)

# Create background only once
bg = Image.new("RGB", (W, H))
pixels = bg.load()

for y in range(H):
    for x in range(W):
        glow = max(0, 1 - math.sqrt((x-180)**2 + (y-250)**2)/500)
        pixels[x, y] = (
            int(BLUE[0] + glow*5),
            int(BLUE[1] + glow*25),
            int(BLUE[2] + glow*45)
        )

def draw_banana(d, x, y, scale=1):
    points = [
        (x, y+20*scale),
        (x+20*scale, y-10*scale),
        (x+75*scale, y-15*scale),
        (x+100*scale, y+10*scale),
        (x+70*scale, y+5*scale),
        (x+30*scale, y+30*scale)
    ]
    d.polygon(points, fill=YELLOW)
    d.line(points[:4], fill=(255, 225, 100), width=4)

def draw_atom(d, cx, cy, t):
    for angle in [0, 60, 120]:
        d.ellipse(
            (cx-75, cy-28, cx+75, cy+28),
            outline=CYAN, width=2
        )
    d.ellipse((cx-13, cy-13, cx+13, cy+13), fill=YELLOW)
    ex = cx + math.cos(t*3)*75
    ey = cy + math.sin(t*3)*28
    d.ellipse((ex-7, ey-7, ex+7, ey+7), fill=WHITE)

def draw_text(d, text, y, font=font_big, color=WHITE):
    box = d.textbbox((0, 0), text, font=font)
    width = box[2] - box[0]
    d.text(((W-width)//2, y), text, font=font, fill=color)

for frame in range(DURATION*FPS):
    t = frame/FPS
    img = bg.copy()
    d = ImageDraw.Draw(img)

    # Decorative moving particles
    for i in range(12):
        x = int((i*47 + t*25) % W)
        y = (i*83) % H
        d.ellipse((x, y, x+3, y+3), fill=CYAN)

    if t < 6:
        draw_text(d, "DID YOU KNOW?", 100)
        draw_banana(d, 125, 270, 1.1)
        draw_text(d, "BANANAS!", 440, font_mid, YELLOW)

    elif t < 15:
        draw_text(d, "BANANAS ARE", 90, font_mid)
        draw_text(d, "NATURALLY", 135)
        draw_text(d, "RADIOACTIVE!", 180, font_mid, YELLOW)
        draw_banana(d, 130, 300, 0.9)
        draw_atom(d, 180, 470, t)

    elif t < 24:
        draw_text(d, "THE SCIENCE", 90)
        draw_atom(d, 180, 260, t)
        draw_text(d, "POTASSIUM-40", 390, font_mid, YELLOW)
        draw_text(d, "A NATURAL ISOTOPE", 430, font_small)
        draw_text(d, "FOUND IN BANANAS", 460, font_small)

    else:
        draw_text(d, "SCIENCE IS", 150, font_mid)
        draw_text(d, "AMAZING!", 195, font_big, YELLOW)
        draw_text(d, "BRIGHTATOM LAB", 350, font_mid)
        draw_text(d, "FOLLOW FOR MORE", 400, font_small, CYAN)

    img.save(f"frames/frame_{frame:04d}.png")

# Voice narration
script = (
    "Did you know bananas are naturally radioactive? "
    "They contain potassium, including a tiny amount of "
    "a natural radioactive isotope called potassium forty. "
    "This produces a very small amount of radiation. "
    "It is a normal part of nature. "
    "Science is amazing. Follow BrightAtom Lab for more!"
)

subprocess.run([
    "espeak-ng", "-w", "voice.wav", script
], check=True)

subprocess.run([
    "ffmpeg", "-y",
    "-framerate", str(FPS),
    "-i", "frames/frame_%04d.png",
    "-i", "voice.wav",
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-shortest",
    OUT
], check=True)

print("VIDEO CREATED:", OUT)
