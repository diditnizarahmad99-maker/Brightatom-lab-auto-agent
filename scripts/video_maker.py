
import os
import math
import subprocess
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FPS = 24
OUT = "brightatom_first_short.mp4"

BLUE = (16, 43, 99)
CYAN = (22, 198, 232)
YELLOW = (255, 198, 41)
WHITE = (255, 255, 255)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(size):
    return ImageFont.truetype(FONT_PATH, size)

def run(cmd):
    subprocess.run(cmd, check=True)

def background(t):
    im = Image.new("RGB", (W, H))
    px = im.load()

    for y in range(H):
        for x in range(W):
            glow = max(0, 1 - math.sqrt(
                ((x-W/2)/650)**2 + ((y-H/2)/900)**2
            ))
            px[x, y] = (
                int(BLUE[0] + glow*5),
                int(BLUE[1] + glow*25),
                int(BLUE[2] + glow*45)
            )

    d = ImageDraw.Draw(im, "RGBA")

    for i in range(22):
        x = (i*137 + int(t*35)) % W
        y = (i*211) % H
        r = 3 + (i % 4)
        d.ellipse((x-r, y-r, x+r, y+r),
                  fill=(22,198,232,100))

    return im

def banana(d, t):
    bob = math.sin(t*2)*15
    cx, cy = W//2, 510 + bob

    upper, lower = [], []
    for i in range(101):
        u = i/100
        x = cx - 180 + 360*u
        curve = 105*math.sin(math.pi*u)
        width = 65*(math.sin(math.pi*u)**0.65)
        upper.append((x, cy + curve - width))
        lower.append((x, cy + curve + width))

    d.polygon(upper + lower[::-1], fill=YELLOW)

    d.line(upper, fill=(255,235,130), width=13)
    d.line(lower, fill=(210,140,20), width=9)

    d.ellipse((cx-190, cy-12, cx-160, cy+25),
              fill=(100,65,30))
    d.ellipse((cx+160, cy-10, cx+190, cy+20),
              fill=(90,55,25))

    d.text((cx, cy+180), "BANANA", font=font(36),
           fill=WHITE, anchor="mm")

def atom(d, t):
    cx, cy = W//2, 550
    pulse = 1 + 0.08*math.sin(t*4)

    for angle in [0, 60, 120]:
        d.arc(
            (cx-190*pulse, cy-95*pulse,
             cx+190*pulse, cy+95*pulse),
            start=angle, end=angle+180,
            fill=CYAN, width=5
        )

    d.ellipse((cx-52,cy-52,cx+52,cy+52),
              fill=YELLOW, outline=WHITE, width=5)

    for i in range(8):
        a = t*2 + i*math.pi/4
        x = cx + math.cos(a)*155
        y = cy + math.sin(a)*72
        d.ellipse((x-11,y-11,x+11,y+11),
                  fill=WHITE)

    d.text((cx, cy+150), "POTASSIUM-40",
           font=font(32), fill=WHITE, anchor="mm")

def headline(d, text, y=180, size=43):
    d.text((W//2+3,y+3), text, font=font(size),
           fill=(0,0,0), anchor="mm")
    d.text((W//2,y), text, font=font(size),
           fill=WHITE, anchor="mm")

def scene(im, t):
    d = ImageDraw.Draw(im, "RGBA")

    if t < 6:
        headline(d, "DID YOU KNOW?", 190)
        banana(d, t)

    elif t < 15:
        headline(d, "BANANAS ARE", 180, 40)
        headline(d, "NATURALLY RADIOACTIVE!", 245, 35)
        atom(d, t)

    elif t < 24:
        headline(d, "THE SCIENCE", 190)
        atom(d, t)
        d.rounded_rectangle((75,850,645,990),
                            radius=28, fill=(22,198,232,45),
                            outline=CYAN, width=3)
        d.text((W//2,900), "TINY AMOUNT OF",
               font=font(27), fill=WHITE, anchor="mm")
        d.text((W//2,950), "NATURAL RADIATION",
               font=font(29), fill=YELLOW, anchor="mm")

    else:
        headline(d, "SCIENCE IS", 300, 48)
        headline(d, "AMAZING!", 370, 62)
        d.ellipse((W//2-90,520,W//2+90,700),
                  outline=CYAN, width=8)
        d.text((W//2,610), "BA", font=font(65),
               fill=YELLOW, anchor="mm")
        d.text((W//2,850), "BRIGHTATOM LAB",
               font=font(38), fill=WHITE, anchor="mm")
        d.text((W//2,920), "FOLLOW FOR MORE",
               font=font(27), fill=CYAN, anchor="mm")

    # Moving bottom progress line
    progress = min(1, t/30)
    d.rounded_rectangle((50,1190,670,1202),
                        radius=6, fill=(255,255,255,55))
    d.rounded_rectangle((50,1190,50+620*progress,1202),
                        radius=6, fill=YELLOW)

    return im

def main():
    narration = (
        "Did you know bananas are naturally radioactive? "
        "They contain potassium, including a tiny amount "
        "of a natural radioactive isotope called potassium forty. "
        "This produces a very small amount of radiation. "
        "It is a normal part of nature. "
        "You do not need to worry about eating bananas. "
        "Science is amazing. Follow BrightAtom Lab for more!"
    )

    with open("narration.txt", "w", encoding="utf-8") as f:
        f.write(narration)

    run([
        "espeak-ng", "-v", "en-us", "-s", "140",
        "-f", "narration.txt", "-w", "voice.wav"
    ])

    os.makedirs("frames", exist_ok=True)

    # Fixed 30-second visual sequence
    total_frames = FPS * 30

    for i in range(total_frames):
        t = i/FPS
        im = background(t)
        im = scene(im, t)
        im.save(f"frames/frame_{i:05d}.png")

    run([
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", "frames/frame_%05d.png",
        "-i", "voice.wav",
        "-vf", "scale=720:1280,format=yuv420p",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-shortest",
        "-movflags", "+faststart",
        OUT
    ])

    print("VIDEO CREATED:", OUT)

if __name__ == "__main__":
    main()
