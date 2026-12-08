"""Burn a tracking arrow into the DSH demo video, pointing at the cc-brain recall tool-call rows.

The rows move (the list grows and scrolls), so each frame is template-matched for the
"mcp__cc-brain__recall" text and the arrow is drawn at the first match.

  uv run --no-project --with opencv-python-headless --with pillow --with numpy \
      python annotate.py IN.mp4 TEMPLATE.png OUT.mp4
"""

import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, tmpl_path, out = sys.argv[1:4]
FONT = "/Users/bammar/Library/Fonts/Inter-Bold.otf"
COLOR = (217, 119, 87)          # RGB accent
THRESH = 0.72
TIP_GAP = 10                    # px between arrow tip and the row's icon
FADE = 8                        # frames


def sprite(scale=3):
    """Arrow + label, drawn large then downscaled for anti-aliasing. Tip is at the right-middle."""
    w, h = 190, 64
    im = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = 44 * scale
    d.line([(6 * scale, y), ((w - 16) * scale, y)], fill=COLOR + (255,), width=4 * scale)
    d.polygon([((w - 2) * scale, y), ((w - 20) * scale, y - 9 * scale), ((w - 20) * scale, y + 9 * scale)],
              fill=COLOR + (255,))
    f = ImageFont.truetype(FONT, 19 * scale)
    d.text((6 * scale, 6 * scale), "cc-brain recall", font=f, fill=COLOR + (255,))
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    return a[..., :3][..., ::-1], a[..., 3:] / 255.0, (w, 44)   # BGR, alpha, tip offset


rgb, alpha, (tip_x, tip_y) = sprite()
tmpl = cv2.cvtColor(cv2.imread(tmpl_path), cv2.COLOR_BGR2GRAY)

cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow",
                        "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
assert enc.stdin is not None

last, miss, vis, hits = None, 99, 0.0, 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    x0, x1 = 280, 560                                   # the tool-call text column
    res = cv2.matchTemplate(gray[:, x0:x1], tmpl, cv2.TM_CCOEFF_NORMED)
    ys, xs = np.where(res >= THRESH)
    if len(ys):
        i = int(np.argmin(ys))                          # topmost recall row
        my, mx = int(ys[i]), int(xs[i]) + x0
        last, miss = (mx, my + tmpl.shape[0] // 2), 0
        hits += 1
    else:
        miss += 1
    vis = min(1.0, vis + 1 / FADE) if (last and miss < 6) else max(0.0, vis - 1 / FADE)
    if last and vis > 0:
        # tip sits just left of the row's "Tool call" icon (~92 px left of the mcp__ text)
        tx, ty = last[0] - 92 - TIP_GAP, last[1]
        ox, oy = tx - tip_x, ty - tip_y
        h, w = alpha.shape[:2]
        if ox >= 0 and oy >= 0 and oy + h <= H:
            roi = frame[oy:oy + h, ox:ox + w].astype(np.float32)
            a = alpha * vis
            frame[oy:oy + h, ox:ox + w] = (rgb * a + roi * (1 - a)).astype(np.uint8)
    enc.stdin.write(frame.tobytes())

enc.stdin.close()
enc.wait()
print(f"matched {hits} frames")
