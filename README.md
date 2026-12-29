# JEPA-HL · Five robot tasks in 4,856 bytes

**What happens when someone nudges a block halfway through a grasp?** Watch the green **E** at 6 seconds. Both controllers face the same push. The one on the right takes a fresh look and finishes spelling **JEPA**.

[![Two simulated PiPER arms try the same task. The original controller fails on the left. The revised controller recovers on the right.](media/demo.webp)](https://github.com/HHFBM/jepa-hl/raw/refs/heads/main/media/demo.mp4)

[**Watch the 15-second MP4**](https://github.com/HHFBM/jepa-hl/raw/refs/heads/main/media/demo.mp4) · [Interactive replay (download HTML)](JEPA-Lab.html) · [Readable Python](policy_readable.py) · [中文说明](README.zh-CN.md)

This is a MuJoCo experiment based on [Jiayi Weng’s challenge](https://x.com/Trinkle23897/status/2137792253796175998). JEPA here means the **four physical letters**. We used [Heuristic Learning](https://trinkle23897.github.io/beating-neural-nets/) to improve an existing robot controller by editing its Python source after observing failures. At runtime the controller gets a task ID and RGB images. The controller runs without a neural network, language model or demonstration data.

## What changed in the code?

The original [4,955-byte controller](seed.py) could already perform all five tasks under standard camera settings. Changing the camera gain exposed two failures.

1. **An object could disappear from the color mask.** Four independent coding sessions tried fixes. [W](round1/W/freeze.md) divided each RGB channel by its own peak before comparing colors. That took the score from 70 to 118 passes on the same 120 development trials.
2. **The arm could keep backing away from a block.** Four new sessions started from W. [U](round2/U/freeze.md) remembered the last rejected letter. After backing up and looking again from above, the arm could retry that letter without getting stuck on the same wrist-camera warning. It also reused the color masks across cameras.

W and all four second-round candidates passed 200/200 on the next development set. The predefined size tiebreaker picked [U](heldout/policy.py) at **4,856 bytes**. That count covers the full policy source, including perception and motion control. It excludes the simulator, robot geometry, numerical libraries and evaluation code.

## How well did it work?

Following the [author’s note on randomized starts and separate evaluation](https://x.com/Trinkle23897/status/2137818220208046514), we froze the policy before drawing new test seeds. On **the same 500 trials**, the original passed **287** and the final policy passed **500**. Both passed all 100 trials with unmodified images. On the 400 with altered camera gain, the score rose from **187 to 400**. The original was only tested on this 500-trial subset.

| Task | Original · paired | Final · paired | Final · full test |
|---|---:|---:|---:|
| Arrange J, E, P, A | 31/100 | 100/100 | 1,000/1,000 |
| Recover after one push | 31/100 | 100/100 | 1,000/1,000 |
| Stand two pens in a cup | 92/100 | 100/100 | 1,000/1,000 |
| Turn one cube face | 63/100 | 100/100 | 1,000/1,000 |
| Insert one earbud and close the lid | 70/100 | 100/100 | 1,000/1,000 |
| **Total** | **287/500** | **500/500** | **5,000/5,000** |

**Scope.** These are local simulation results. The two letter tasks share layouts, giving 4,000 distinct starts across 5,000 trials. Each task had 200 unmodified and 800 randomly gain-shifted camera trials. Camera geometry, background and lighting were fixed. The cube solver uses a separate static model for inverse kinematics. Repeated pushes, heavy occlusion, real hardware and a head-to-head comparison with a learned policy remain untested.

[Original logs](heldout/seed.jsonl) · [Final logs](heldout/final.jsonl) · [Frozen configuration](heldout/freeze.json) · [Scoring rules](arena.py) · [Rankings](heldout/ranking.json)

## Try it

Download [JEPA-Lab.html](JEPA-Lab.html) with GitHub’s **Download raw file** button and open it locally. The Chinese-language viewer includes three synchronized replays, code differences and all eight submissions. The preview above is the second held-out push trial at 2× speed. The green E moved 33.3 mm.

To check the archive with Python 3.12 and no external packages, run these commands from the repository root. They verify the records and rebuild the viewer as `index.html`.

```sh
python audit.py --records-only
python make_page.py
```

To run a fresh pair in MuJoCo, use a Python 3.12 environment with OpenGL support.

```sh
python -m pip install -r requirements.txt
python fetch_scenes.py
python audit.py
python demo_server.py
```

The server opens a local browser. Choose **新场景实测**, a task and two versions. Both versions run on the same new scene. The archived scores stay unchanged. For a terminal-only test, run `python practice.py seed.py heldout/policy.py --n 4`.

<details>
<summary>Reproduce the search or render the video</summary>

The archive contains [round 1](round1), [round 2](round2) and 57 candidate development evaluations, including unsuccessful variants. We adapted the two-round, four-session procedure in [Appendix A.1](https://trinkle23897.github.io/beating-neural-nets/) to manipulation. The original run used separate Codex contexts with instructions limiting their working directories. Those boundaries were enforced by instructions alone. The sessions started in batches and shared an existing motion schedule.

- `python pipeline.py replay ../hl_replay --jobs 8` reruns the archived submissions on the development seeds and draws a **new** final test. Choose a directory that does not exist.
- `python pipeline.py generate ../hl_new --jobs 8 --parallel 2` starts eight new sessions with an authenticated Codex CLI. This optional workflow incurs model usage and executes generated code. Use an isolated environment. Outputs can differ from the archived run.
- To regenerate the MP4 and animated preview from the recorded head-camera samples, install `imageio-ffmpeg` and run `python media/render.py demo3.json`. The renderer needs Segoe UI and Consolas or the DejaVu fonts.

Use Python without `-O` so verification assertions run. Simulation was tested on Windows with Python 3.12, NumPy 1.26.4 and MuJoCo 3.3.7. Graphics drivers can affect pixel values.

</details>

## Credits

The [11M-ACT simulation](https://github.com/rippuzzle/11M-ACT/tree/8533bf30343477ed0408229fa8af19685395bbd8/sim) supplies the scenes and inspired the evaluator. The setup script fetches the pinned assets and verifies their hashes. See [third-party notices](THIRD_PARTY_NOTICES.md). This is an independent adaptation of [Weng’s HL method](https://trinkle23897.github.io/learning-beyond-gradients/).
