# Reading copy of heldout/policy.py, reformatted with ast.unparse and annotated.
# The byte limit and all reported scores apply to the frozen original.

from numpy import *

W = arctan2

Z = 1000

# Closed-form inverse kinematics for one PiPER arm. Return six joint targets and two finger positions.
def I(i, x, y, z, t, w, a=pi / 2, l=0.221):
    x += 0.246 - 0.492 * i
    y += 0.254
    r = hypot(x, y) - l * cos(a)
    h = z + l * sin(a) - 0.135
    d = hypot(r, h)
    u = W(h, r)
    p = W(-x, y)
    b = 0.28503
    c = 0.25171
    j = 3.00585 - u - arccos((d * d + b * b - c * c) / (2 * d * b))
    k = 0.17472 - u + arccos((d * d + c * c - b * b) / (2 * d * c))
    return r_[p, j, k - j, 0, 0.087266 + a - k, p - t, w, w]

H = hstack([I(i, 0.72 * i - 0.36, -0.05, 0.12, 0, 0.016) for i in (0, 1)])

# Project masked pixels to the work plane. A complex number stores each (x, y) point.
def V(m, h, w=0):
    y, x = nonzero(m)
    n = len(m)
    f = 0.890457 / n
    v = (n / 2 - y - 0.5) * f
    z = h / (0.871121 - 0.491068 * v)
    p = (x + 0.5 - n * 2 / 3) * f * z + 1j * (z * (0.491068 + 0.871121 * v) - 0.259)
    return (p, z ** 3 / sum(z ** 3)) if w else p

# Interpolate one arm between target poses with a cosine ramp, leaving the other arm fixed.
def M(q, i, k):
    s = s_[i * 8:i * 8 + 8]
    for n, e in k:
        d = q * 1
        d[s] = e
        for j in range(n):
            yield (q + (d - q) * (1 - cos(pi * (j + 1) / n)) / 2)
        q[:] = d

# Round 1, W. Normalize each channel by its own peak before applying color thresholds.
def G(a):
    global r, g, b
    r, g, b = moveaxis(a * 255.0 / a.max((0, 1)), 2, 0)

# Round 2, U. Share the four letter masks between head and wrist views (J, E, P, A).
def U():
    return [(b - r > 80) & (b - g > 20), (g - r > 90) & (g - b > 40), (r - g > 100) & (r - b > 100), (r - b > 100) & (g - b > 80)]

# Arrange the four letters. The same code handles the single-push variant.
# o remembers the last rejected letter for this episode. After backing off and taking a new
# head image, do not abort a second time on the same wrist check. The loop allows three passes.
def J(c=0):
    yield H
    o = -1
    for _ in 'abc':
        G(c('head'))
        D = []
        for i, m in enumerate(U()):
            p, w = V(m, 0.53, 1)
            u = p @ w
            t = angle((p - u) ** 2 @ w / [-252 + 359j, -484, -172 + 211j, -162][i]) / 2
            D.append((u - [8.1 - 9.06j, -5.48, -4.62 + 10j, -3.55j][i] / Z * exp(1j * t), t))
        for i in (0, 3, 1, 2):
            x, t = D[i]
            y = (i - 1.5) * 0.119 + 0.08j
            if x.imag > 0.04:
                continue
            l = i < 1 and abs(x - D[2][0]) < 0.076
            h = i // 2
            d = [-32j if l else 19 + 6j, -19 - 17j, -18 - 18j, 20 - 27j][i] / Z

            def f(z, w, e=1):
                u = t * e
                p = (x if e else y) + d * exp(1j * u)
                return I(h, p.real, p.imag, z / Z, u + (-1.57 if l else 0.313 * (i == 3)), w / Z)
            k = H * 1
            a = H[8 * h:8 * h + 8]
            yield from M(k, h, [(21, f(65, 11))])
            G(c('LR'[h] + 'wrist')[2::4, 2::4])
            p = argwhere(U()[i])
            if i != o and (not l) and (len(p) < 80 or abs(p.mean(0) @ [1, 1j] - [67 + 77j, 48 + 89j, 45 + 90j, 45 + 72j][i]) >= 6):
                o = i
                yield from M(k, h, [(21, a)])
                break
            yield from M(k, h, [(10, f(16, 11)), (4, f(16, 2)), (11, f(61, 2)), (24, f(61, 2, 0)), (11, f(18, 2, 0)), (5, f(18, 11, 0)), (10, f(61, 11, 0)), (21, a)])
        else:
            return

# Locate the cup and both pens, then run one pick-and-place sequence per arm.
def P(c=0):
    q = hstack([I(i, i * 0.62 - 0.31, 0.018, 0.105, W(0.064 - 0.128 * i, 0.272), 0.024, l=0.2255) for i in (0, 1)])
    yield q
    G(c)
    p = V((g - r > 18) & (g - b > 9), 0.468)
    p = p[(abs(p.real) < 0.06) & (p.imag > 0.07)]
    x = (p.real.min() + p.real.max()) / 2
    y = p.imag.max() - 0.0377
    for i, m in enumerate([b < 70, r - g > 30]):
        s = 2 * i - 1
        p = V(m, 0.5442)
        p = p[(abs(p.real - s * 0.165) < 0.067) & (abs(p.imag) < 0.13)]
        u = p[p.imag > p.imag.max() - 0.035].mean()
        v = p[p.imag < p.imag.min() + 0.011].mean()
        a = angle(u - v)
        z = (u + v) / 2 + 0.0545 * exp(1j * a)
        t = a - pi / 2
        h = W(s * 0.133, 0.37)
        j = W(s * 0.246 - z.real, z.imag + 0.254)
        d = [(z.real, z.imag, H, t, pi / 2) for H in [0.11, 0.048, 0.0105]] + [(s * 0.113, 0.116, 0.241, h - (j - t) / 2, 0.8)] + [(x + s * 0.014, y, H, W(s * 0.232 - x, y + 0.254), 0) for H in [0.235, 0.151]]

        def f(k, w):
            *p, a = d[int(k)]
            return I(i, *p, w, a, 0.2255)
        yield from M(q, i, [(n, f(k, w / Z)) for k, n, w in zip('012222103445555430', [20, 12, 10, 4, 6, 5, 10, 14, 27, 26, 6, 28, 6, 5, 4, 24, 28, 25], [24] * 4 + [3] * 9 + [16] * 4 + [24])])

# Locate the case and earbud. Insert with the right arm and close the lid with the left.
def A(c=0):
    q = H * 1
    yield q
    G(c)
    a, j = ogrid[:720, :960]
    y = nonzero(r[210:320, 330:530] > 155)[0].min() + 210
    c = V((a >= y) & (a < y + 4) & (abs(j - 430) < 100) & (r > 155), 0.457)
    c = c.real.mean() + 1j * c.imag.max() - 0.0281j
    p = V((r > 92) & (abs(a - 420) < 80) & (abs(j - 665) < 95), 0.546)
    u = p.mean()
    t = angle(sum((p - u) ** 2)) / 2 - 0.11
    u += 0.00041 + 0.00031j + 0.0004j * t + 0.005 * exp(1j * t)

    def d(x, y, h, w, a):
        return I(1, x, y, h, W(0.246 - x, 0.254 + y), w, a)
    yield from M(q, 1, [(n, I(1, u.real, u.imag, h / Z, t - pi / 2, w / Z)) for n, h, w in [(26, 70, 16), (12, 13, 16), (6, 13, 4), (15, 109, 4)]] + [(n, d(c.real - 0.0155, c.imag, h / Z, w / Z, 0.36) if h else d(0.051, 0.009, 0.183, w / Z, 0.81)) for n, h, w in [(24, 0, 4), (18, 146, 4), (10, 74, 4), (11, 39, 4), (7, 39, 14), (12, 78, 14), (12, 146, 14), (18, 0, 14)]] + [(25, H[8:])])
    yield from M(q, 0, [(n, I(0, c.real, c.imag + y / Z, z / Z, 0, 0.004)) for n, y, z in [(22, 55, 95), (13, 50, 78), (15, -2, 78), (12, -12, 63), (14, -12, 110)]] + [(25, H[:8])])

import mujoco as j

O = j.MjModel.from_xml_path('scene/cube.xml')

# Estimate the cube pose from RGB and solve two-arm inverse kinematics with a separate static model.
def C(c=0):
    D = j.MjData(O)
    X = r_[0.25, 1.73, -0.75, -1.2, 0.95, -0.85, 0.044, 0.044, -0.25, 1.63, -0.85, 0.95, 1, 1.16, 0.044, 0.044]
    yield X
    G(c)
    p, w = V((g > 180) & (r < 90) & (b < 162), 0.490326, 1)
    u = p @ w
    a = angle(-((p - u) ** 2 @ w)) / 2
    u -= 0.021 * exp(1j * a)
    x, y = (u.real, u.imag)

    def F(a, i=0):
        c, s = (cos(a), sin(a))
        return roll([[c, 0, s], [0, 1, 0], [-s, 0, c]], (i, i), (0, 1))
    A = F(a, 1)
    H = A @ F(-0.78)
    E = empty
    J = E((6, O.nv))
    q = E(4)
    v = E(3)
    for i in range(1, 185):
        I = lambda *t: interp(i, *t)
        z = I([13, 29, 35, 59, 128, 152, 158, 174], [0.092, 0.0315, 0.0315, 0.104, 0.104, 0.032, 0.032, 0.092])
        B = A @ F(-0.78 * clip((z - 0.036) / 0.068, 0, 1))
        L = B @ F(-0.25) * [1, -1, -1]
        for h, P, R in [(0, [x, y, z] - 0.016 * B[:, 0] - 1.25 * maximum(z - 0.043, 0) * (i > 158) * L[:, 2], L), (1, [x, y, 0.104] + I([59, 73, 116, 128], [0.055, 0.021, 0.021, 0.055]) * H[:, 0], H @ F(-I([79, 111], [0, 1.57]), -1) @ F(-pi / 2))]:
            S = s_[h * 8:h * 8 + 6]
            for _ in range(9):
                D.qpos[S] = X[S]
                j.mj_kinematics(O, D)
                j.mj_comPos(O, D)
                b0 = D.body('LR'[h] + 'tool')
                T = b0.xmat.reshape(3, 3)
                p = b0.xpos + 0.13 * T[:, 2]
                j.mju_mat2Quat(q, (R @ T.T).ravel())
                j.mju_quat2Vel(v, q, 1.0)
                e = r_[P - p, v]
                if e @ e < 1e-12:
                    break
                j.mj_jac(O, D, J[:3], J[3:], p, b0.id)
                K = J[:, S]
                d = linalg.solve(K.T @ K + eye(6) * 1e-05, K.T @ e)
                X[S] = clip(X[S] + d / maximum(1, abs(d).max() / 0.3), *O.jnt_range[:6].T)
        for t, m in [(6, [29, 35, 152, 158]), (14, [73, 79, 111, 116])]:
            X[t:t + 2] = I(m, [0.044, 0.023, 0.023, 0.044])
        yield X

# Return the home-pose generator and the command stream expected by arena.py.
def controller(t):
    f = [J, P, C, A]['jpca'.index(t[0])]

    def run(c):
        k = f(c)
        next(k)
        return k
    return (lambda: next(f()), run)
