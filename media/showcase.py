"""Render the five-task JEPA-HL film from frozen policies and holdout seeds.

Run from the project root after fetch_scenes.py. Requires Pillow and either
imageio-ffmpeg or ffmpeg on PATH. No data from a spectator camera is passed
to a controller. A mismatch with the archived result stops the render.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import arena
from arena import mj, np
from PIL import Image, ImageDraw, ImageOps
from render import ffmpeg, font

FPS = 30  # Every recorded 20 Hz control pose appears once. Playback is 1.5x.
WIDTH, HEIGHT = 1280, 720
TOP, VIEW_H = 88, 516
INK, WHITE, MUTED, LINE = "#101820", "#F4F7F9", "#B4C3CF", "#32434E"
MINT, AMBER = "#65E7C2", "#FFB363"
TASKS = ("jepa", "pen", "cube", "airpods", "push")
TITLES = ("Arrange the letters", "Stand two pens in a cup",
          "Turn a cube face", "Pack an earbud", "Recover after a push")
# Duration includes the final pose and an explicit hold after the settling period.
SECONDS = (17, 20, 8, 12, 19)
INTRO, END = 3, 4
TOTAL = INTRO + sum(SECONDS) + END


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


class Replay:
    def __init__(self, task, who="final"):
        self.task = task
        self.scene = "jepa" if task == "push" else task
        seed = read("heldout/manifest.json")["seeds"][task][int(task == "push")]
        path = "seed.py" if who == "seed" else "heldout/policy.py"
        expected = read("heldout/ranking.json")["results"][who]["sha256"]
        if arena.activate(ROOT / path) != expected:
            raise ValueError(f"Unexpected controller: {path}")
        with (ROOT / "heldout" / f"{who}.jsonl").open(encoding="utf8") as log:
            archived = next(v for v in map(json.loads, log)
                            if v["task"] == task and v["seed"] == seed)
        self.poses = []

        def record(model, data, k):
            # The referee sends one final settled pose with k == -1.
            self.poses.append(data.qpos.copy())

        try:
            self.row = arena.trial(task, seed, record=record)
            self.row["force"] = list(self.row["force"])
        finally:
            arena.environment(self.scene)[1].close()
        for key in ("raw_start", "fixed", "force", "at", "shots", "steps",
                    "passed", "error", "gains", "push", "last10"):
            if self.row[key] != archived[key]:
                raise ValueError(f"Replay disagrees with {who} {task} on {key}")
        if not np.allclose(self.row["end"], archived["end"], rtol=0, atol=1e-5):
            raise ValueError(f"End pose disagrees with {who} {task}")
        self.steps = self.row["steps"]
        self.finish = self.steps + (25 if task == "pen" else 10)
        if len(self.poses) != self.steps + 2:
            raise ValueError("Unexpected recording length")
        print(task, who, seed, self.steps, self.row["passed"], flush=True)

    def pose(self, k):
        if k >= self.finish:
            return self.poses[-1]
        return self.poses[min(k, self.steps)]


def angle(data, joint):
    return round(abs(math.degrees(data.joint(joint).qpos[0])))


def views(task, k, d):
    """Primary and detail cameras. Free-camera tuples are x, y, z, distance, azimuth, elevation."""
    if task == "push":
        return (("head", "Original policy"), ("head", "After HL"))
    if task == "jepa":
        primary = ((0, -.003, .046, .523, 90, -62), "Table view")
        arm = "LRLR"[min(k // 117, 3)]
        if k % 117 < 97 and k < 448:
            detail = (arm + "wrist", ("Left" if arm == "L" else "Right") + " wrist")
        else:
            idx = min(k // 117, 3)
            detail = (((-.178,.178,-.06,.06)[idx], .079, .03, .204, 90, -68), "Placement")
        return primary, detail
    if task == "pen":
        primary = ((0,.10,.094,.60,90,-57), "Table view")
        if k < 93 or 260 <= k < 353:
            hand = "L" if k < 93 else "R"
            detail = (hand + "wrist", "Left wrist" if hand == "L" else "Right wrist")
        else:
            detail = ((0,.2,.122,.368,108 if k < 260 else 75,-19), "Cup view")
        return primary, detail
    if task == "cube":
        primary = ((-.014,-.007,.073,.28,110,-39), "Two-arm view")
        if 46 <= k < 139:
            detail = ("Rwrist", "Right wrist")
        else:
            detail = ((-.013,-.007,.041,.172,85,-47), "Cube view")
        return primary, detail
    primary = ((.025,.03,.06,.365,90,-54), "Table view")
    if 16 <= k < 158:
        detail = ("Rwrist", "Right wrist")
    elif 209 <= k < 264:
        detail = ("Lwrist", "Left wrist")
    else:
        detail = ((-.038,.051,.044,.175,66,-36), "Case view")
    return primary, detail


def caption(task, k, done, d):
    if task == "jepa":
        if done:
            return "All four letters are aligned in the target row."
        return ("The left arm moves J to the first position.",
                "The right arm places A at the far end.",
                "The left arm picks up E and fills the second slot.",
                "The right arm places P between E and A.")[min(k // 117, 3)]
    if task == "pen":
        if done:
            return "Both pens stand upright after the grippers let go."
        if k < 94:
            return "The left gripper picks up the black pen near its cap."
        if k < 260:
            return "The wrist turns the pen upright and lowers it into the cup."
        if k < 354:
            return "The right gripper picks up the red pen."
        return "The second pen slides in beside the first."
    if task == "cube":
        if done:
            return f"One face turned {angle(d, 'twist')}°. The cube is upright again."
        if k < 63:
            return "The left gripper lifts and tilts the cube."
        if k < 126:
            return "The left arm holds the cube while the right arm turns one face."
        return "The left arm returns the cube to the table."
    if task == "airpods":
        if done:
            return "The earbud is seated and the lid is closed."
        if k < 67:
            return "The right arm picks up a single earbud."
        if k < 155:
            return "The right wrist lines the earbud up with the left slot."
        if k < 211:
            return "The right arm clears the case for the other gripper."
        return "The left arm folds the lid shut."
    if done:
        return "Only the revised policy finishes the row."
    if k < 133:
        return "Both trials start with the same layout and reduced camera gain."
    if k < 240:
        return "Watch the green E. Both trials receive the same push."
    if k < 315:
        return "E moves 33.3 mm. The revised policy backs up and looks again."
    if k < 397:
        return "The left gripper picks up E at its new position."
    return "The right gripper places P to complete the row."


def label(draw, xy, text, size, color=WHITE, weight="regular", anchor="lm"):
    draw.text(xy, text, font=font(size, weight), fill=color, anchor=anchor)


def pill(draw, x, y, text, color=WHITE, bg=INK, size=19):
    w = int(font(size, "bold").getlength(text)) + 30
    draw.rounded_rectangle((x, y, x + w, y + 36), 8, fill=bg)
    label(draw, (x + 15, y + 17), text, size, color, "bold")


def brand(pen, y=44):
    # A pair of gripper jaws.
    for x, v in ((32, 1), (67, -1)):
        pen.line([(x+9*v,y-14),(x,y-14),(x,y+14),(x+9*v,y+14)], MINT, 5)
    label(pen, (85,y-1), "JEPA-HL", 29, WHITE, "bold")


def stamp(k):
    return f"{k//FPS//60:02d}:{k//FPS%60:02d}"


class Chapter:
    def __init__(self, i):
        self.i, self.task = i, TASKS[i]
        self.final = Replay(self.task)
        self.pair = self.task == "push"
        self.orig = Replay("push", "seed") if self.pair else self.final
        if self.pair:
            for key in ("raw_start","fixed","force","at","gains","push"):
                if self.orig.row[key] != self.final.row[key]:
                    raise ValueError(f"Pair mismatch on {key}")
            if self.final.row["at"] != 240 or round(self.final.row["jump_mm"],1) != 33.3:
                raise ValueError("Unexpected push")
        self.limit = SECONDS[i] * FPS
        self.offset = (INTRO + sum(SECONDS[:i])) * FPS
        self.model = mj.MjModel.from_xml_path(str(ROOT / "scene" / (self.final.scene + ".xml")))
        if self.task in ("pen", "airpods"):
            name = "cup" if self.task == "pen" else "case"
            self.model.body(name).pos[:2] = self.final.row["fixed"]
        self.d = mj.MjData(self.model)
        # Spectator lights are separate from the simulation used for scoring.
        if not self.pair:
            self.model.light_diffuse[:] *= .63
            self.model.light_specular[:] *= .55
        self.w = 616 if self.pair else 806
        self.renderer = mj.Renderer(self.model, height=VIEW_H, width=self.w)
        self.cached = {}

    def close(self):
        self.renderer.close()

    def observe(self, spec, width, k):
        cam = spec
        if not isinstance(spec, str):
            x,y,z,dist,az,el = spec
            cam = mj.MjvCamera()
            mj.mjv_defaultCamera(cam)
            cam.lookat[:] = [x,y,z]
            cam.azimuth, cam.elevation, cam.distance = az, el, dist
        r = self.renderer
        r.update_scene(self.d, camera=cam)
        r.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = int(not self.pair)
        rgb = r.render()
        if self.pair:
            rgb = np.rint(rgb*np.array(self.final.row["gains"])).clip(0,255).astype("uint8")
        start = (self.w-width)//2
        out = Image.fromarray(rgb[:,start:start+width,:])
        if self.pair and 198 <= k <= 292:
            # Project E onto the calibrated head image for the viewer.
            p = self.d.body("E").xpos - self.d.cam("head").xpos
            a,b,c = self.d.cam("head").xmat.reshape((3,3)).T @ p
            foc = .5*VIEW_H / math.tan(math.radians(24))
            x,y = width/2 - a*foc/c, VIEW_H/2 + b*foc/c
            pen = ImageDraw.Draw(out)
            radius = 52 if k < 240 else 52 + 9*max(0, 1-(k-240)/20)
            pen.ellipse((x-radius,y-radius,x+radius,y+radius), outline=AMBER, width=4)
        return out

    def frame(self, k):
        frame = Image.new("RGB",(WIDTH,HEIGHT),INK)
        pen = ImageDraw.Draw(frame)
        brand(pen)
        pen.line((235,27,235,62), LINE, 2)
        label(pen,(263,44),f"{self.i+1:02} / 05",23,MINT,"number")
        label(pen,(390,42),TITLES[self.i],33,WHITE,"bold")
        label(pen,(1256,44),"MuJoCo    /    1.5×",22,MUTED,"bold","rm")
        self.d.qpos[:] = self.final.pose(k)
        mj.mj_forward(self.model,self.d)
        specs = views(self.task,k,self.d)
        for side, run in enumerate((self.orig,self.final)):
            width = self.w if not side else 1232-self.w
            x = 20 if not side else 28+self.w
            if self.pair:
                self.d.qpos[:] = run.pose(k)
                mj.mj_forward(self.model,self.d)
            cam,name = specs[side]
            key = (width,cam,run.pose(k).tobytes())
            if side not in self.cached or self.cached[side][0] != key:
                self.cached[side] = (key,self.observe(cam,width,k))
            frame.paste(self.cached[side][1],(x,TOP))
            accent = (AMBER if not side else MINT) if self.pair else WHITE
            pill(pen,x+16,TOP+15,name,accent)
            if k >= run.finish and (self.pair or side==0):
                ok = run.row["passed"]
                pill(pen,x+width-105,TOP+15,"PASS" if ok else "FAIL",INK,MINT if ok else AMBER)
            if side and self.task=="cube":
                pill(pen,x+16,TOP+VIEW_H-52,f"Face rotation   {angle(self.d,'twist')}°",MINT)
        done = k >= self.final.finish
        msg = caption(self.task,k,done,self.d)
        label(pen,(29,651),msg,26,MINT if done else WHITE,"bold")
        label(pen,(1250,652),stamp(self.offset+k)+" / "+stamp(TOTAL*FPS),22,MUTED,"number","rm")
        for j in range(5):
            left = 29+246*j
            pen.rounded_rectangle((left,690,left+236,696),3,fill=LINE)
            f = 1 if j<self.i else k/(self.limit-1) if j==self.i else 0
            if f>0:
                pen.rounded_rectangle((left,690,left+round(236*f),696),3,fill=MINT)
        return frame


def intro(images):
    for k in range(INTRO*FPS):
        tile = Image.new("RGB",(WIDTH,HEIGHT),INK)
        p = ImageDraw.Draw(tile)
        brand(p,54)
        label(p,(1248,54),"Dual PiPER arms    /    MuJoCo simulation",23,MUTED,"bold","rm")
        label(p,(28,141),"Five tasks in",58,WHITE,"bold")
        x = int(28 + font(58,"bold").getlength("Five tasks in "))
        label(p,(x,141),"4,856 bytes of Python",58,MINT,"bold")
        for j,name in enumerate(("Two pens","Quarter turn","Earbud insertion")):
            xx = 28+411*j
            tile.paste(images[j][k],(xx,218))
            pill(p,xx+14,550,name)
        label(p,(29,657),"Heuristic Learning",27,WHITE,"bold")
        label(p,(1250,657),"No neural network at runtime",23,MUTED,"regular","rm")
        yield tile


def outro(stills):
    results = read("heldout/ranking.json")["results"]
    before = results["seed"]["total"]
    n = results["seed"]["n"]
    samples = read("heldout/manifest.json")["seeds"]
    paired = {(t,s) for t in TASKS for s in samples[t][:n]}
    with (ROOT/"heldout/final.jsonl").open(encoding="utf8") as log:
        after = sum(r["passed"] for r in map(json.loads,log) if (r["task"],r["seed"]) in paired)
    tile = Image.new("RGB",(WIDTH,HEIGHT),INK)
    p = ImageDraw.Draw(tile)
    brand(p,55)
    label(p,(1247,55),"MuJoCo    /    Held-out results",23,MUTED,"bold","rm")
    for j,im in enumerate(stills):
        tile.paste(im,(27+j*247,115))
    label(p,(640,340),"Same 500 trials across five tasks",37,WHITE,"bold","mm")
    for x,name,score,tint in ((340,"Original policy",before,AMBER),(940,"After Heuristic Learning",after,MINT)):
        label(p,(x,421),name,28,MUTED,"bold","mm")
        label(p,(x,510),f"{score} / {len(paired)}",80,tint,"number","mm")
    p.line((640,399,640,554),LINE,2)
    p.line((28,608,1252,608),LINE,2)
    label(p,(30,659),"Simulation only",23,MUTED,"bold")
    label(p,(1250,659),"github.com/HHFBM/jepa-hl",26,WHITE,"number","rm")
    for _ in range(END*FPS):
        yield tile


def encode(path, frames):
    cmd = [ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
           "-i", "pipe:0", "-an", "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
           "-c:v", "libx264", "-preset", "veryfast", "-threads", "5", "-crf", "17",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-g", str(2*FPS), "-bf", "0", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for frame in frames:
                proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"Failed to encode {path.name}")


def film(directory):
    tiles, ends = [[],[],[]], []
    samples = {1: (369, 0, 836), 2: (52, 1, 211), 3: (60, 2, 836)}
    for i in range(len(TASKS)):
        chapter = Chapter(i)

        def collect():
            for k in range(chapter.limit):
                image = chapter.frame(k)
                if i in samples:
                    first, tile, left = samples[i]
                    if first <= k < first+INTRO*FPS:
                        tiles[tile].append(image.crop((left+9, TOP+66, left+409, TOP+450)))
                if k == chapter.limit-1:
                    box = [(120,204,738,553), (836,230,1262,477), (138,210,727,552),
                           (837,220,1262,470), (676,237,1225,554)][i]
                    ends.append(ImageOps.fit(image.crop(box),(237,150),Image.Resampling.LANCZOS))
                yield image

        try:
            encode(directory/f"{i+1}.mp4", collect())
        finally:
            chapter.close()
        print("Finished", TITLES[i], flush=True)
    encode(directory/"0.mp4", intro(tiles))
    encode(directory/"6.mp4", outro(ends))
    (directory/"shots.txt").write_text("".join(f"file '{i}.mp4'\n" for i in range(7)),
                                       encoding="ascii")
    markers = [";FFMETADATA1", "title=JEPA-HL | Five tasks in 4,856 bytes"]
    start = 0
    for name, length in zip(("Overview", *TITLES, "Paired results"), (INTRO, *SECONDS, END)):
        markers += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={1000*start}",
                    f"END={1000*(start+length)}", f"title={name}"]
        start += length
    (directory/"chapters.txt").write_text("\n".join(markers)+"\n", encoding="utf8")
    subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "concat", "-safe", "1",
                    "-i", "shots.txt", "-i", "chapters.txt", "-map", "0:v",
                    "-map_metadata", "1", "-map_chapters", "1", "-c:v", "copy", "-movflags", "+faststart", "demo.mp4"],
                   cwd=directory, check=True)


def preview(path, dest):
    # A lower frame rate keeps the full-length README animation lightweight.
    cmd = [ffmpeg(), "-loglevel", "error", "-i", str(path), "-vf",
           "fps=5,scale=768:432:flags=lanczos",
           "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        images = []
        while True:
            data = proc.stdout.read(768*432*3)
            if not data:
                break
            images.append(Image.frombytes("RGB",(768,432),data))
        if proc.wait() or len(images) != TOTAL*5:
            raise ValueError(f"Unexpected preview length: {len(images)} frames")
    for quality in (76,63,50):
        images[0].save(dest, format="WEBP", save_all=True, append_images=images[1:],
                       duration=200, loop=0, quality=quality, method=3, minimize_size=False)
        if dest.stat().st_size < 9_500_000:
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--preview-only", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(exist_ok=True, parents=True)
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory(dir=output, prefix="render-") as tmp:
        tmp = Path(tmp)
        if not args.preview_only:
            film(tmp)
            (tmp/"demo.mp4").replace(output/"demo.mp4")
        preview(output/"demo.mp4", tmp/"demo.webp")
        (tmp/"demo.webp").replace(output/"demo.webp")
    for ext in ("mp4","webp"):
        print(ext, (output/f"demo.{ext}").stat().st_size, "bytes", TOTAL, "seconds")


if __name__ == "__main__":
    main()
