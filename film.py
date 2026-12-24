# film.py: vertical 1080x1920 @ 30 fps reel composer for "Christmas Eve".
# Top (1080x1200): scene.scene(t) through the 4x dot-matrix finish.
# Bottom (1080x720): live scrolling Python editor (scene.py & music.py),
# with syntax highlighting, active function cursor, and live note/bulb status bar.
import argparse
import ast
import os
import re
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import music
import scene

FPS = 30
WV, HV, TOP = 1080, 1920, 1200
COVER = 15.4                                            # cozy cover frame timestamp
FILES = ("scene.py", "music.py")
SRC = {
    f: open(os.path.join(HERE, f), encoding="utf-8").read().splitlines()
    for f in FILES
}
FN = {
    f: {
        n.name: (n.lineno, n.end_lineno)
        for n in ast.parse("\n".join(SRC[f])).body
        if isinstance(n, ast.FunctionDef)
    }
    for f in FILES
}
NAMES = set().union(*FN.values()) | {"np", "math", "music", "scene"}

# Narrative timeline: (start_sec, phase_label, file_index, function_name)
ACTS = [
    (0.0, "darkness", 0, "story"),
    (0.9, "the spark", 1, "melody"),
    (2.3, "the spark", 0, "run"),
    (4.2, "the spark", 0, "spark"),
    (6.5, "fairy lights", 0, "levels"),
    (8.3, "fairy lights", 1, "tine"),
    (music.T_STAR, "the star", 0, "star"),
    (11.3, "the fire roars", 0, "flames"),
    (12.3, "a warm room", 0, "sheen"),
    (13.2, "snow outside", 0, "snow"),
    (14.0, "the cat sleeps", 0, "pose"),
    (15.9, "slow breaths", 0, "cat"),
    (18.0, "a log pops", 0, "fur"),
    (19.3, "fast asleep", 0, "draw_cat"),
    (20.9, "cocoa steaming", 0, "steam"),
    (music.T_CODA, "lights out", 1, "when"),
    (24.0, "lights out", 0, "levels"),
    (26.3, "the last notes", 1, "music_box"),
    (music.T_LAST, "embers", 0, "dots"),
    (28.7, "darkness", 0, "dots"),
]

FONT = scene.load_font(24)
SMALL = scene.load_font(22)
KW = set(
    "def return for in if else elif import from as while and or not "
    "None True False continue break lambda global with class".split()
)
BG, GUT, HL = (22, 24, 32), (90, 96, 120), (44, 50, 70)


def tokens(text):
    """Lightweight syntax tokenizer for the scrolling code panel."""
    if text.lstrip().startswith("#"):
        return [(text, (110, 118, 140))]
    out = []
    for m in re.finditer(r'(#.*$)|("[^"]*"|\'[^\']*\')|(\b\d+\.?\d*\b)|([A-Za-z_]\w*)|(\s+)|(.)', text):
        tok = m.group(0)
        if m.group(1):
            col = (110, 118, 140)
        elif m.group(2):
            col = (152, 200, 120)
        elif m.group(3):
            col = (236, 160, 100)
        elif m.group(4):
            col = (198, 140, 236) if tok in KW else (120, 180, 240) if tok in NAMES else (222, 226, 236)
        else:
            col = (222, 226, 236)
        out.append((tok, col))
    return out


def editor(t, total_sec=music.LOOP):
    """Render the 1080x720 code-editor panel for timestamp t."""
    k = max(i for i, a in enumerate(ACTS) if a[0] <= t)
    t0, phase, which, fn = ACTS[k]
    t1 = ACTS[k + 1][0] if k + 1 < len(ACTS) else max(total_sec, music.LOOP)
    src = SRC[FILES[which]]
    a, b = FN[FILES[which]][fn]
    cur = a + int(min(max((t - t0) / max(t1 - t0, 1e-6), 0.0), 0.999) * (b - a + 0.999))

    im = Image.new("RGB", (WV, HV - TOP), BG)
    d = ImageDraw.Draw(im)

    # Tab header
    d.rectangle((0, 0, WV, 52), fill=(30, 33, 44))
    x = 0
    for i, name in enumerate(FILES):
        w = int(d.textlength(name, font=SMALL)) + 48
        if i == which:
            d.rectangle((x, 0, x + w, 52), fill=BG)
            d.rectangle((x, 0, x + w, 3), fill=(230, 200, 120))
        d.text((x + 24, 13), name, font=SMALL, fill=(222, 226, 236) if i == which else (120, 126, 150))
        x += w
    d.text((WV - 330, 13), "● running · 30 fps", font=SMALL, fill=(120, 220, 140))

    # Scrolling code lines
    lh, top = 32, 64
    rows = (HV - TOP - top - 44) // lh
    first = max(1, min(len(src) - rows + 1, cur - rows // 2))
    for i in range(rows):
        n = first + i
        if n > len(src):
            break
        y = top + i * lh
        if n == cur:
            d.rectangle((0, y - 3, WV, y + lh - 5), fill=HL)
        d.text((14, y), f"{n:>4}", font=FONT, fill=GUT if n != cur else (230, 200, 120))
        x = 90
        for tok, col in tokens(src[n - 1][:65]):
            d.text((x, y), tok, font=FONT, fill=col)
            x += d.textlength(tok, font=FONT)

    # Bottom status line synced to music.MELODY & scene.INFO
    info = scene.INFO
    notes = [n for n in music.MELODY if n[0] <= t < n[0] + n[1] * music.BEAT * 1.6 + 0.3]
    note = f"♪ {notes[-1][2]:<3}" if notes else "♪ ·  "
    d.rectangle((0, HV - TOP - 40, WV, HV - TOP), fill=(30, 33, 44))
    d.text(
        (24, HV - TOP - 33),
        f"{note} · {phase} · bulbs {info['lit']}/{scene.NB} · {fn}()",
        font=SMALL,
        fill=(160, 166, 190),
    )
    return im


def frame(i, fps=FPS, total_sec=music.LOOP):
    """Compose one 1080x1920 vertical frame (dot-matrix scene on top, editor below)."""
    t = i / fps
    canvas = Image.new("RGB", (WV, HV))
    canvas.paste(Image.fromarray(scene.dots(scene.scene(t), i)), (0, 0))
    canvas.paste(editor(t, total_sec), (0, TOP))
    return canvas


def render_video(out_path, seconds=music.LOOP, fps=FPS, preset="slow"):
    """Pipe composed frames into FFmpeg and mux with audio.wav."""
    wav = os.path.join(HERE, "audio.wav")
    if not os.path.exists(wav):
        subprocess.run([sys.executable, os.path.join(HERE, "music.py")], check=True)

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    n_frames = int(round(seconds * fps))
    cover_idx = int(round(COVER * fps))
    cmd = [
        "ffmpeg", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WV}x{HV}", "-r", str(fps), "-i", "-",
        "-i", wav,
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", preset, "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{seconds:.3f}", "-movflags", "+faststart",
        out_path,
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(n_frames):
            f = frame(i, fps=fps, total_sec=seconds)
            if seconds >= COVER and i == cover_idx:
                f.save(os.path.join(HERE, "cover.jpg"), quality=90)
            ff.stdin.write(f.tobytes())
            if (i + 1) % fps == 0 or i + 1 == n_frames:
                print(f"rendered {i + 1}/{n_frames} frames ({(i + 1) / fps:.1f}s / {seconds:.1f}s)", flush=True)
    finally:
        ff.stdin.close()
        rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"saved {out_path} ({seconds:.1f}s, {n_frames} frames @ {fps} fps, {size_mb:.2f} MB)")


def main():
    p = argparse.ArgumentParser(description="Render vertical Christmas Eve reel with scrolling code.")
    p.add_argument("-o", "--out", default=os.path.join(HERE, "christmas-eve.mp4"), help="Output MP4 path")
    p.add_argument("-s", "--seconds", type=float, default=music.LOOP, help="Duration in seconds (default: 30.0)")
    p.add_argument("--fps", type=int, default=FPS, help="Frames per second (default: 30)")
    p.add_argument("--preset", default="slow", help="x264 encoding preset (default: slow)")
    args = p.parse_args()
    render_video(args.out, seconds=args.seconds, fps=args.fps, preset=args.preset)


if __name__ == "__main__":
    main()
