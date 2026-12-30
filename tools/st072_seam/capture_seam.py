"""Read-only UE editor ground sampling. Capture one approach per invocation."""
import csv
import math
from pathlib import Path


def sample(center, stride, half, top, bottom, reverse, trace):
    x, y = center
    dx, dy = stride
    if (type(half) is not int or not 1 <= half <= 10000 or type(reverse) is not bool
            or not all(map(math.isfinite, (x, y, dx, dy, top, bottom)))
            or top <= bottom or (dx == 0 and dy == 0)):
        raise ValueError("Invalid transect")
    rows = []
    previous = None
    for offset in range(-half, half + 1):
        i = -offset if reverse else offset
        point = (x + i * dx, y + i * dy)
        if not all(map(math.isfinite, point)) or point == previous:
            raise ValueError("Invalid station spacing")
        previous = point
        z = trace((*point, top), (*point, bottom))
        if z is not None and (not math.isfinite(z) or not bottom <= z <= top):
            raise ValueError("Hit outside trace")
        rows.append((i, "MISS" if z is None else z))
    return rows


def ground(ue, world, channel, start, end):
    hit = ue.SystemLibrary.line_trace_single(
        world, ue.Vector(*start), ue.Vector(*end), channel, False, [],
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
                  lambda start, end: ground(unreal, world, channel, start, end))
    with (parent / target.name).open("x", encoding="utf8", newline="") as stream:
        write(rows, stream, center, stride, top, bottom, world.get_path_name(), str(channel))
    return len(rows)
