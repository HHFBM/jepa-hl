"""Prepare independent author directories, without exposing future evaluation samples."""
from pathlib import Path
import hashlib,json,shutil,sys
R=Path(__file__).resolve().parent
mode=int(sys.argv[1])
parent=R/('seed.py' if mode==1 else 'round1/winner.py')
assert parent.exists()
common="""独立进行一轮 Heuristic Learning。已提供上轮五项双臂控制策略 start.py。依据开发反馈直接修改 Python 的算法，实现能泛化的一个程序。目标是相同约束下提高最差任务成功率，再提高平均成功率，再缩小原始文件。原始单文件最多 5,000 字节，包含所有视觉、动作、控制、常量，按原始字节计量。不能压缩自解包或依赖外部新文件。
只使用本目录提供的输入、开发交互和 NumPy、MuJoCo 标准数学能力。不要看其他目录、会话、历史、网络或其他解法。不调用其他智能体或模型，不改动 arena.py、practice.py、start.py、scene 文件。禁止神经网络、梯度下降、示范、向环境写入状态、读取评分、种子、对象位姿、私有元数据、帧源信息、跨试验记忆或特例。运行时只接收任务标识及允许的 RGB，魔方可用如起点所示的独立静态模型。开发时可看自己在 fit 上的轨迹和误差。
保持接口和机械动作时序、扰动协议不变。场景中每五次有一次保留原始颜色，其余用随机曝光和 RGB 三通道增益模拟相机变化，具体见 arena.py。部署不能读取增益。每次任务随机摆放。对每项用相同开发种子配对比较。正式排名由外层评测器单独执行。
先将至少五个不同假说、可观察预期、淘汰条件记入 ideas.md，后续不要覆盖。再独立编写至少两个结构有区别的版本。每次用开发成绩决定下一步，做两次以上实质比较或反证，并删减不必要部分。任何失败尝试也保留。使用 python -B practice.py a.py b.py --n 4 生成逐条 fit 记录，早期起点见 baseline.json。可以用 --offset 6 另做对照。只运行本工作目录内的策略。将一个实际评测过的版本原样复制为 choice.py，另写 freeze.md 记录实验、假说和取舍、剩余风险。到此交卷。"""
for slot in ('WXYZ' if mode==1 else 'RSTU'):
 d=R/('round'+str(mode))/slot
 d.mkdir(parents=True)
 for f in ['arena.py','practice.py']:shutil.copy(R/f,d/f)
 shutil.copytree(R/'scene',d/'scene')
 shutil.copyfile(parent,d/'start.py')
 shutil.copyfile(R/('baseline.json' if mode==1 else 'round1/fit_feedback.json'),d/'baseline.json')
 variant='base' if slot in 'WZST' else 'extended' if slot in 'XY' else 'revised'
 v={'base':'先定位共同错误和相近成功样本，尝试更换观察表示或推断规则。','extended':'拓展探索范围。比较至少两种会在同一输入上做出不同判断的策略，尽量近似构造反例。','revised':'正面挑战起点。比较保留与替换关键步骤时的分歧和回归，若已满分，寻求更短的等价表达并实测。'}[variant]
 (d/'task.md').write_text(common+'\n'+v+'\n',encoding='utf-8')
 print(slot,variant,hashlib.sha256(parent.read_bytes()).hexdigest()[:12])

