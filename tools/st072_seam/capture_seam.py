"""Read-only UE editor ground sampling. Capture one approach per invocation."""
import csv
import math
from pathlib import Path


def stations(center, stride, half):
    """Validate the entire grid at CSV reader precision before any trace."""
    if type(half) is not int or not 1 <= half <= 10000:
        raise ValueError("Invalid station count")
    x, y = map(float, center)
    dx, dy = map(float, stride)
    points = []
    for i in range(-half, half + 1):
        point = (x + i * dx, y + i * dy)
        if not all(map(math.isfinite, point)) or (points and point == points[-1][1]):
            raise ValueError("Invalid station spacing")
        points.append((i, point))
    return points


def sample(center, stride, half, top, bottom, reverse, trace, *, vector=None):
    if (type(reverse) is not bool or not math.isfinite(top)
            or not math.isfinite(bottom) or float(top) <= float(bottom)):
        raise ValueError("Invalid transect")
    points = stations(center, stride, half)
    if reverse:
        points.reverse()
    # Validate the actual converted endpoints before issuing any trace.
    rays = []
    seen = set()
    for i, point in points:
        start, end = (*point, top), (*point, bottom)
        if vector is not None:
            start, end = vector(*start), vector(*end)
            xy = (start.x, start.y)
            if (not all(map(math.isfinite, (*xy, end.x, end.y, start.z, end.z)))
                    or xy != (end.x, end.y) or start.z <= end.z or xy in seen):
                raise ValueError("Invalid converted trace geometry")
            seen.add(xy)
        rays.append((i, start, end))
    rows = []
    for i, start, end in rays:
        # Vector conversion can narrow the segment relative to CSV bounds.
        low, high = (bottom, top) if vector is None else (end.z, start.z)
        z = trace(start, end)
        if z is not None and (not math.isfinite(z) or not bottom <= z <= top
                              or not low <= z <= high):
            raise ValueError("Hit outside trace")
        rows.append((i, "MISS" if z is None else z))
    return rows


def ground(ue, world, channel, start, end):
    hit = ue.SystemLibrary.line_trace_single(
        world, start, end, channel, False, [],
        ue.DrawDebugTrace.NONE, False)
    if hit is None:
        return None
    blocking, penetrating, _, _, _, impact = ue.GameplayStatics.break_hit_result(hit)[:6]
    if penetrating:
        raise ValueError("Trace starts inside collision")
    return impact.z if blocking else None


def write(rows, stream, center, stride, top, bottom, world_name, channel_name):
    writer = csv.writer(stream)
    writer.writerow(("transect_v1", *center, *stride, top, bottom, world_name, channel_name))
    writer.writerow(("index", "ground_z_cm"))
    writer.writerows(rows)


def export(output, center, stride, half, top, bottom, reverse, channel):
    target = Path(output)
    parent = target.parent.resolve(strict=True)
    if (parent.drive.upper() != "V:" or target.suffix.lower() != ".csv"
            or ":" in target.name or target.is_reserved()):
        raise ValueError("Expected a fresh CSV on verified V storage")
    import unreal
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world:
        raise ValueError("No editor world")
    rows = sample(center, stride, half, top, bottom, reverse,
                  lambda start, end: ground(unreal, world, channel, start, end),
                  vector=unreal.Vector)
    with (parent / target.name).open("x", encoding="utf8", newline="") as stream:
        write(rows, stream, center, stride, top, bottom, world.get_path_name(), str(channel))
    return len(rows)
