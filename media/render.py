"""Make a silent, paired replay from the archived JEPA demo3.json.

Python 3.10+ with Pillow and imageio-ffmpeg, or Pillow and ffmpeg on PATH.
Usage: python -B media/render.py demo3.json
Outputs are written next to this script unless --output is supplied.
Only the archived JPEG images are used. Each panel holds its last observation
until its next sample, including when one trial finishes before the other.
"""
import argparse
import base64
import io
import json
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CONTROL_HZ = 20
SPEED = 2
FPS = CONTROL_HZ * SPEED
HOLD = 2  # playback seconds
WIDTH, HEIGHT = 992, 558
PANEL_SIZE = 480, 360
PANEL_X = 12, 500
PANEL_Y = 110
DARK = "#10171f"
BAR = "#1b2632"
TEXT = "#f6f8fb"
MUTED = "#c2ccd9"
DIM = "#8090a4"
AMBER = "#ffae61"
TEAL = "#58e1c0"


@lru_cache(None)
def font(size, weight="regular"):
    choices = {
        "bold": ("segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"),
        "regular": ("segoeui.ttf", "DejaVuSans.ttf", "Arial.ttf", "arial.ttf"),
        "number": ("consolab.ttf", "DejaVuSansMono-Bold.ttf", "Courier New Bold.ttf"),
    }
    for name in choices[weight]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise RuntimeError("Install Segoe UI and Consolas, or the DejaVu font family.")


def load_pair(path):
    pair = json.loads(path.read_text(encoding="utf8"))
    left, right = pair["a"], pair["b"]
    if (pair["task"], left["who"], right["who"]) != ("push", "seed", "final"):
        raise ValueError("Expected the held-out push comparison in demo3.json.")
    for key in ("fixed", "raw_start", "pushed", "at", "force", "step"):
        if left[key] != right[key]:
            raise ValueError(f"Unpaired inputs at {key}")
    if left["step"] != 5:
        raise ValueError("Expected the 4 Hz head camera archive.")
    for trial in (left, right):
        # compare.py stores 0, 5, 10, ... and a final sample after ten settling steps.
        trial["done"] = trial["steps"] + 10
        if len(trial["frames"]) != trial["steps"] // trial["step"] + 2:
            raise ValueError("Missing camera samples.")
        frames = []
        for encoded in trial.pop("frames"):
            with Image.open(io.BytesIO(base64.b64decode(encoded))) as image:
                if image.size != PANEL_SIZE:
                    raise ValueError("Camera frame size changed.")
                frames.append(image.convert("RGB"))
        trial["images"] = frames
    return left, right


def draw_layout(left, right, step):
    finish = max(left["done"], right["done"])
    impact = left["at"]
    canvas = Image.new("RGB", (WIDTH, HEIGHT), DARK)
    pen = ImageDraw.Draw(canvas)

    def label(x, y, s, size=20, color=TEXT, weight="regular", anchor="lm"):
        pen.text((x, y), s, font=font(size, weight), fill=color, anchor=anchor)

    label(22, 26, "JEPA block recovery", 25, TEXT, "bold")
    label(WIDTH-24, 26, "MuJoCo simulation   ·   Held-out trial   ·   2× speed",
          19, MUTED, anchor="rm")
    for trial, x, title, col in zip((left, right), PANEL_X, ("Original policy", "After HL"), (AMBER, TEAL)):
        pen.rounded_rectangle((x, 55, x+479, PANEL_Y+10), radius=10, fill=BAR)
        pen.rounded_rectangle((x+17, 71, x+21, 94), radius=2, fill=col)
        label(x+34, 82, title, 24, TEXT, "bold")
        ended = step >= trial["done"]
        frame = trial["images"][-1] if ended else trial["images"][min(step, trial["steps"]) // trial["step"]]
        canvas.paste(frame, (x, PANEL_Y))
        if ended:
            result, accent = ("PASS", TEAL) if trial["passed"] else ("FAIL", AMBER)
            pen.rounded_rectangle((x+383, 67, x+462, 98), radius=7, fill=accent)
            label(x+423, 82, result, 18, DARK, "bold", "mm")

    pushed = left["pushed"]
    if step < impact+5:
        message = "Arrange the four blocks to spell JEPA."
    elif step < finish:
        message = (f"A push moved block {pushed} by {left['jump']:.1f} mm in both trials."
                   if left["jump"] == right["jump"] else f"Both trials received the same push on {pushed}.")
    else:
        message = ("Only the HL policy placed all four blocks."
                   if right["passed"] and not left["passed"] else "Both trials have ended.")
    label(24, 503, message, 22, TEXT, "bold")
    label(WIDTH-24, 504, f"{step/CONTROL_HZ:05.2f} / {finish/CONTROL_HZ:05.2f} s", 21, MUTED, "number", "rm")
    start, end, track_y = 24, WIDTH-24, 533
    pos = lambda t: start+round((end-start)*t/finish)
    pen.rounded_rectangle((start, track_y-3, end, track_y+3), radius=3, fill="#364556")
    if step:
        pen.rounded_rectangle((start, track_y-3, pos(step), track_y+3), radius=3, fill=TEAL)
    px = pos(impact)
    pen.ellipse((px-8, track_y-8, px+8, track_y+8), fill=DARK)
    pen.ellipse((px-5, track_y-5, px+5, track_y+5), fill=AMBER if step >= impact else DIM)
    return canvas


def ffmpeg():
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except ImportError:
        return shutil.which("ffmpeg") or "ffmpeg"


def write_mp4(path, frames, finish):
    command = [ffmpeg(), "-loglevel", "error", "-y", "-f", "rawvideo",
               "-vcodec", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
               "-framerate", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-preset", "medium", "-threads", "4", "-crf", "15", "-g", str(FPS),
               "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-movflags", "+faststart", str(path)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for k in range(finish + HOLD*FPS):
            if k in frames:
                pixels = frames[k].tobytes()
            process.stdin.write(pixels)
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Video encoding failed.")


def write_preview(path, frames):
    # Keep timestamps of the sampled frames and hold the two final states.
    starts = [round(1000*k/FPS) for k in frames]
    durations = [b-a for a,b in zip(starts,starts[1:])] + [HOLD*1000]
    images = [im.resize((864,486), Image.Resampling.LANCZOS) for im in frames.values()]
    images[0].save(path, save_all=True, append_images=images[1:], loop=0,
                   duration=durations, quality=86, method=4, minimize_size=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path, help="demo3.json from compare.py")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    left, right = load_pair(args.pair)
    # At 20 Hz control, a clip's last settled state is not necessarily on the
    # 4 Hz grid. Switch to it only when its full settling interval has elapsed.
    finish = max(left["done"], right["done"])
    keys = {left["done"], right["done"]}
    for side in (left, right):
        keys.update(range(0, side["steps"]+1, side["step"]))
    frames = {k: draw_layout(left, right, k) for k in sorted(keys)}
    write_mp4(args.output/"recovery.mp4", frames, finish)
    write_preview(args.output/"recovery.webp", frames)
    for file in ("recovery.mp4", "recovery.webp"):
        print(file, (args.output/file).stat().st_size)
    print("Seconds:", finish/FPS + HOLD, "Layout frames:", len(frames))


if __name__ == "__main__":
    main()

