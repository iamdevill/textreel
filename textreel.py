#!/usr/bin/env python3
"""TextReel - script likho, vertical reel ready.

Turn a plain-text script into a 1080x1920 MP4 reel with big bold text,
word-by-word pop animation, style presets and a progress bar.
No watermark, no account, no paid tools.

Script format (scenes separated by a blank line):

    [LABEL] Pehli line yahan
    dusri line bhi chalegi

    Agla scene yahan
    ...

Usage:
    python3 textreel.py script.txt --style comedy --out reel.mp4
    python3 textreel.py script.txt --style creator --audio voice.mp3
    python3 textreel.py --demo

Needs: Python 3.9+, Pillow, ffmpeg on PATH.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass

WIDTH, HEIGHT = 1080, 1920
VERSION = "0.1.0"

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSans-ExtraBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
DEVANAGARI_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-ExtraBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
]

STYLES = {
    "comedy": {   # yellow/black, Roz Ka Scene style
        "bg_top": (255, 214, 64), "bg_bottom": (255, 170, 0),
        "text": (20, 20, 20), "highlight": (255, 255, 255),
        "highlight_bg": (20, 20, 20), "pill_bg": (20, 20, 20),
        "pill_text": (255, 214, 64), "accent": (255, 90, 60),
        "progress": (20, 20, 20),
    },
    "creator": {  # dark studio, blue/magenta
        "bg_top": (16, 18, 48), "bg_bottom": (58, 16, 72),
        "text": (245, 245, 250), "highlight": (20, 20, 30),
        "highlight_bg": (0, 220, 255), "pill_bg": (255, 0, 170),
        "pill_text": (255, 255, 255), "accent": (0, 220, 255),
        "progress": (255, 0, 170),
    },
    "minimal": {
        "bg_top": (250, 250, 248), "bg_bottom": (232, 232, 228),
        "text": (25, 25, 25), "highlight": (255, 255, 255),
        "highlight_bg": (25, 25, 25), "pill_bg": (25, 25, 25),
        "pill_text": (255, 255, 255), "accent": (200, 200, 200),
        "progress": (25, 25, 25),
    },
    "facts": {    # deep teal
        "bg_top": (4, 60, 64), "bg_bottom": (2, 32, 40),
        "text": (240, 255, 252), "highlight": (4, 40, 44),
        "highlight_bg": (64, 255, 190), "pill_bg": (64, 255, 190),
        "pill_text": (4, 40, 44), "accent": (64, 255, 190),
        "progress": (64, 255, 190),
    },
    "quiz": {     # midnight blue, amber answer highlight, muted teal accent
        "bg_top": (20, 30, 62), "bg_bottom": (42, 36, 70),
        "text": (248, 250, 252), "highlight": (20, 30, 62),
        "highlight_bg": (255, 211, 92), "pill_bg": (255, 211, 92),
        "pill_text": (20, 30, 62), "accent": (38, 92, 96),
        "progress": (255, 211, 92),
    },
}

DEMO_SCRIPT = """[ROZ KA SCENE] Alarm 6 baje ka tha
maine bola bas 5 minute aur

[9 BAJE] Aankh khuli toh
9 baj chuke the

[TWIST] Neend ne mujhe hara diya
lekin sapna toh pura hua

[CTA] Aise dost ko tag karo
jo snooze champion hai
"""


@dataclass
class Scene:
    text: str
    label: str = ""
    seconds: float = 0.0

    @property
    def words(self) -> list:
        return self.text.split()


def parse_script(raw: str) -> list:
    """Parse blank-line separated scenes; optional [LABEL] prefix."""
    scenes = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        block = " ".join(line.strip() for line in block.splitlines() if line.strip())
        if not block:
            continue
        label = ""
        m = re.match(r"^\[([^\]]{1,40})\]\s*(.*)$", block)
        if m:
            label, block = m.group(1).strip(), m.group(2).strip()
        if block:
            scenes.append(Scene(text=block, label=label))
    if not scenes:
        raise ValueError("Script khaali hai. Kam se kam ek scene likho.")
    return scenes


def scene_seconds(scene: Scene, words_per_second: float = 2.4,
                  minimum: float = 1.6, maximum: float = 6.0) -> float:
    return max(minimum, min(maximum, len(scene.words) / words_per_second + 0.7))


def wrap_words(words: list, measure, max_width: int) -> list:
    """Greedy wrap: measure(word) -> pixel width of the word."""
    lines, current, width = [], [], 0
    space = measure(" ")
    for word in words:
        w = measure(word)
        add = w if not current else space + w
        if current and width + add > max_width:
            lines.append(current)
            current, width = [word], w
        else:
            current.append(word)
            width += add
    if current:
        lines.append(current)
    return lines


def find_font(candidates: list) -> str | None:
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)


class Renderer:
    def __init__(self, style_name: str, fps: int = 30):
        from PIL import Image, ImageDraw, ImageFont  # local import: clear error
        self.Image, self.ImageDraw, self.ImageFont = Image, ImageDraw, ImageFont
        self.style = STYLES[style_name]
        self.fps = fps
        self.font_path = find_font(FONT_CANDIDATES)
        self.dev_font_path = find_font(DEVANAGARI_FONT_CANDIDATES) or self.font_path
        if not self.font_path:
            raise RuntimeError("Bold font nahi mila. Noto Sans ya DejaVu install karo.")
        self._font_cache = {}
        self._base_cache = {}

    def font(self, size: int, devanagari: bool = False):
        path = self.dev_font_path if devanagari else self.font_path
        key = (path, size)
        if key not in self._font_cache:
            self._font_cache[key] = self.ImageFont.truetype(path, size)
        return self._font_cache[key]

    def base(self):
        if "base" in self._base_cache:
            return self._base_cache["base"].copy()
        top, bottom = self.style["bg_top"], self.style["bg_bottom"]
        img = self.Image.new("RGB", (WIDTH, HEIGHT), top)
        draw = self.ImageDraw.Draw(img)
        for y in range(HEIGHT):
            t = y / HEIGHT
            draw.line([(0, y), (WIDTH, y)], fill=tuple(
                int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
        # soft accent circles, deterministic per style
        accent = self.style["accent"]
        overlay = self.Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        od = self.ImageDraw.Draw(overlay)
        od.ellipse([-260, -260, 340, 340], fill=accent + (46,))
        od.ellipse([WIDTH - 300, HEIGHT - 420, WIDTH + 320, HEIGHT + 200],
                   fill=accent + (40,))
        od.ellipse([WIDTH - 190, 240, WIDTH - 40, 390], fill=accent + (34,))
        img = self.Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        self._base_cache["base"] = img
        return img.copy()

    def fit_layout(self, scene: Scene):
        """Pick the largest font size whose wrapped text fits the frame."""
        dev = has_devanagari(scene.text)
        max_width = WIDTH - 140
        for size in range(118, 52, -6):
            font = self.font(size, dev)
            measure = lambda w, f=font: f.getlength(w)
            lines = wrap_words(scene.words, measure, max_width)
            line_h = int(size * 1.3)
            if len(lines) * line_h <= 980 and max(
                    sum(measure(w) for w in line) + measure(" ") * (len(line) - 1)
                    for line in lines) <= max_width:
                return font, lines, line_h
        font = self.font(54, dev)
        return font, wrap_words(scene.words, font.getlength, max_width), int(54 * 1.3)

    def frame(self, scene: Scene, scene_index: int, scene_count: int,
              t_in_scene: float, scene_len: float, overall_t: float,
              total_len: float):
        img = self.base()
        draw = self.ImageDraw.Draw(img)
        style = self.style
        font, lines, line_h = self.fit_layout(scene)
        words_total = max(1, len(scene.words))
        # word-by-word pop: words appear across the first 70% of the scene
        reveal_span = scene_len * 0.7
        shown = min(words_total,
                    1 + int((t_in_scene / max(reveal_span, 0.01)) * words_total))
        current = shown - 1

        # label pill
        if scene.label:
            pill_font = self.font(44, has_devanagari(scene.label))
            tw = pill_font.getlength(scene.label)
            x0 = (WIDTH - tw) / 2 - 34
            draw.rounded_rectangle([x0, 150, x0 + tw + 68, 238], radius=44,
                                   fill=style["pill_bg"])
            draw.text(((WIDTH - tw) / 2, 168), scene.label, font=pill_font,
                      fill=style["pill_text"])

        # scene counter
        counter_font = self.font(36)
        counter = f"{scene_index + 1}/{scene_count}"
        cw = counter_font.getlength(counter)
        draw.text((WIDTH - cw - 56, 168), counter, font=counter_font,
                  fill=style["text"])

        # text block, gentle slide-up in the first 0.35s
        block_h = len(lines) * line_h
        slide = 0
        if t_in_scene < 0.35:
            slide = int(46 * (1 - t_in_scene / 0.35) ** 2)
        y = (HEIGHT - block_h) // 2 + slide
        word_pos = 0
        space_w = font.getlength(" ")
        for line in lines:
            line_w = sum(font.getlength(w) for w in line) + space_w * (len(line) - 1)
            x = (WIDTH - line_w) / 2
            for word in line:
                ww = font.getlength(word)
                if word_pos < shown:
                    if word_pos == current and t_in_scene < reveal_span:
                        pad_x, pad_y = 16, 6
                        draw.rounded_rectangle(
                            [x - pad_x, y - pad_y, x + ww + pad_x,
                             y + font.size + pad_y + 14],
                            radius=18, fill=style["highlight_bg"])
                        draw.text((x, y), word, font=font, fill=style["highlight"])
                    else:
                        draw.text((x, y), word, font=font, fill=style["text"])
                x += ww + space_w
                word_pos += 1
            y += line_h

        # progress bar
        frac = min(1.0, overall_t / max(total_len, 0.01))
        draw.rectangle([0, HEIGHT - 14, WIDTH, HEIGHT], fill=style["accent"])
        draw.rectangle([0, HEIGHT - 14, WIDTH * frac, HEIGHT],
                       fill=style["progress"])
        return img


def render(scenes: list, out_path: str, style: str = "comedy", fps: int = 30,
           audio: str | None = None, cover_path: str | None = None) -> dict:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg nahi mila. Pehle ffmpeg install karo.")
    renderer = Renderer(style, fps=fps)
    durations = [scene_seconds(s) for s in scenes]
    total = sum(durations)

    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{WIDTH}x{HEIGHT}", "-r", str(fps), "-i", "-"]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-shortest"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-map", "0:v", "-map", "1:a", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps),
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_path]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        elapsed = 0.0
        for i, (scene, dur) in enumerate(zip(scenes, durations)):
            frames = max(1, int(round(dur * fps)))
            for f in range(frames):
                t = f / fps
                img = renderer.frame(scene, i, len(scenes), t, dur,
                                     elapsed + t, total)
                proc.stdin.write(img.tobytes())
                if cover_path and i == 0 and f == frames - 1:
                    img.save(cover_path, quality=90)
            elapsed += dur
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg fail ho gaya:\n" + err[-1200:])
    except BrokenPipeError:
        raise RuntimeError("ffmpeg beech mein band ho gaya.")
    return {"out": out_path, "seconds": round(total, 1), "scenes": len(scenes),
            "style": style, "size": f"{WIDTH}x{HEIGHT}"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="textreel",
        description="Script likho, vertical reel ready. Bina watermark.")
    parser.add_argument("script", nargs="?", help="script .txt file")
    parser.add_argument("--style", choices=sorted(STYLES), default="comedy")
    parser.add_argument("--out", default="reel.mp4")
    parser.add_argument("--audio", help="voice/music file jo reel ke saath lage")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--cover", help="cover image is path par bhi banao")
    parser.add_argument("--demo", action="store_true", help="demo reel banao")
    args = parser.parse_args(argv)

    try:
        if args.demo:
            scenes = parse_script(DEMO_SCRIPT)
        elif args.script:
            with open(args.script, encoding="utf-8") as f:
                scenes = parse_script(f.read())
        else:
            parser.error("script file do, ya --demo chalao")
        info = render(scenes, args.out, style=args.style, fps=args.fps,
                      audio=args.audio, cover_path=args.cover)
    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
