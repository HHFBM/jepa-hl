# Third-party notices

## Simulation scenes and task definitions

This experiment uses the [11M-ACT simulation by rippuzzle](https://github.com/rippuzzle/11M-ACT/tree/8533bf30343477ed0408229fa8af19685395bbd8/sim). The local evaluator adapts its task definitions, control timing and success checks. Here the object placement, perturbation protocol, RGB gain sampling and evaluation splits are defined in [arena.py](arena.py) and [judge.py](judge.py). The reported scores apply to this setup only.

The XML scenes, STL meshes and upstream evaluation scripts are excluded from this repository. [fetch_scenes.py](fetch_scenes.py) retrieves the four XML scenes and the contents of the mesh directory from commit `8533bf30343477ed0408229fa8af19685395bbd8` on request. The [manifest](heldout/manifest.json) records the expected SHA-256 digests. Refer to the upstream project for terms governing those files.

The PiPER meshes in [sim/lod](https://github.com/rippuzzle/11M-ACT/tree/8533bf30343477ed0408229fa8af19685395bbd8/sim/lod) are accompanied by an [MIT notice](licenses/PiPER-MIT.txt), copyright (c) 2026 aalicecc. This notice applies to that asset directory. The replay images and video were rendered locally from our simulation runs.

## Method

The experiment adapts the code revision procedure in Jiayi Weng’s [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/) to the [JEPA challenge](https://x.com/Trinkle23897/status/2137792253796175998). Weng's [follow-up](https://x.com/Trinkle23897/status/2137818220208046514) motivated drawing new randomized tests after policy selection. This is an independent project.
