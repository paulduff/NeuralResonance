"""Spatial ankle moments from saved geometry. Right-handed cross products in recorded XYZ order."""
import math
from named_muscle_native_analysis import add, bitsvec, cross, dot, f32, mul, sub, xyz

ZERO = (0., 0., 0.)
AXES = ((1., 0., 0.), (0., 0., 1.))
# Numerical resolution for a projected arm in metres (Nm/N).
MARGIN = 1e-9


def rotate(q, x):
    size = math.hypot(*q)
    if len(q) != 4 or not abs(size - 1) <= 2e-6:
        raise ValueError("Invalid rotation")
    q = mul(q, 1/size)
    v = q[:3]
    return add(x, mul(cross(v, add(cross(v, x), mul(x, q[3]))), 2))


def frame(link, state):
    if (link["id"] != state["id"] or link["activeNativeIndices"] != [0, 1]
            or [link[k] for k in ("twistLock", "swingYLock", "swingZLock", "dofCount")] != [1, 0, 1, 3]):
        raise ValueError("Unexpected ankle degrees of freedom")
    foot = bitsvec(state["rotationBits"])
    anchor = tuple(link["anchorRotation"][k] for k in "xyzw")
    pivot = add(bitsvec(state["positionBits"]), rotate(foot, xyz(link["anchorPosition"])))
    return pivot, tuple(rotate(foot, rotate(anchor, a)) for a in AXES)


def position(anchor, state):
    local = tuple(f32(anchor["LocalPositionMeters"][k]) for k in "XYZ")
    return add(bitsvec(state["positionBits"]), rotate(bitsvec(state["rotationBits"]), local))


def path_forces(points):
    """One newton tension in each segment. Internal guides receive both reactions."""
    lengths, forces = [], [ZERO] * len(points)
    for i, (start, end) in enumerate(zip(points, points[1:])):
        size = math.dist(start, end)
        if not math.isfinite(size) or size <= 0:
            raise ValueError("Bad segment")
        lengths.append(size)
        unit = mul(sub(end, start), 1/size)
        forces[i] = add(forces[i], unit)
        forces[i+1] = sub(forces[i+1], unit)
    if not lengths:
        raise ValueError("Incomplete path")
    return math.fsum(lengths), forces


def project(points, forces, on_foot, pivot, axes):
    if not any(on_foot) or all(on_foot):
        raise ValueError("Path must cross the ankle")
    moment = ZERO
    for point, force, selected in zip(points, forces, on_foot, strict=True):
        if selected:
            moment = add(moment, cross(sub(point, pivot), force))
    return tuple(dot(moment, axis) for axis in axes)


def by_length(points, on_foot, pivot, axis, h):
    """Virtual rotation of only the foot. No force vector enters this calculation."""
    def length(theta):
        c, s = math.cos(theta), math.sin(theta)
        moved = []
        for p, moving in zip(points, on_foot, strict=True):
            r = sub(p, pivot)
            shift = add(mul(sub(r, mul(axis, dot(axis, r))), c-1), mul(cross(axis, r), s))
            moved.append(add(p, shift) if moving else p)
        return math.fsum(math.dist(a, b) for a, b in zip(moved, moved[1:]))
    return (length(-h) - length(h))/(2*h)


def isolate(arms, target, sign):
    """Best signed component with one N total pull and zero other projection.

    Two linear equalities imply a vertex uses at most two positive tensions.
    A small nonzero unwanted component cannot be silently discarded.
    """
    if target not in (0, 1) or sign not in (-1, 1) or not arms:
        raise ValueError("Invalid axis, sign or empty path set")
    if not all(len(v) == 2 and all(map(math.isfinite, v)) for v in arms.values()):
        raise ValueError("Invalid projected arm")
    candidates = []
    names = sorted(arms)
    for i, a in enumerate(names):
        x = arms[a][1-target]
        if x == 0:
            candidates.append({a: 1.})
        for b in names[i+1:]:
            y = arms[b][1-target]
            if x < 0 < y or y < 0 < x:
                d = abs(x) + abs(y)
                candidates.append({a: abs(y)/d, b: abs(x)/d})
    best = None
    for weights in candidates:
        projected = [math.fsum(w*arms[n][k] for n, w in weights.items()) for k in (0, 1)]
        assert abs(math.fsum(weights.values()) - 1) < 1e-14 and min(weights.values()) > 0
        assert abs(projected[1-target]) < 1e-14
        value = sign*projected[target]
        if best is None or value > best["signedArmM"]:
            best = dict(signedArmM=value, resolved=value > MARGIN, fractions=weights, xzM=projected)
    return best


def coverage(arms):
    return {label: isolate(arms, axis, sign)
            for axis, name in enumerate("XZ")
            for sign, label in ((1, "+"+name), (-1, "-"+name))}
