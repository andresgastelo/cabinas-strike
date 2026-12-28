"""Sample a selected UE road spline without changing the level."""
import csv
import math
from pathlib import Path

from station import FIELDS, load


def capture(points, distances, position, origin, yaw):
    """Use survey station labels only. XY must come from the engine callback."""
    if len(distances) != len(points) or not all(map(math.isfinite, distances)):
        raise ValueError('Expected one finite spline distance per survey point')
    ox, oy = origin
    if not all(map(math.isfinite, (ox, oy, yaw))):
        raise ValueError('Invalid import transform')
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    rows = []
    for i, (a, b) in enumerate(zip(distances, distances[1:])):
        if b <= a:
            raise ValueError('Spline distances must increase')
        start, end = points[i][0], points[i+1][0]
        steps = math.ceil(end-start)
        for j in range(steps+1):
            if i and not j:
                continue
            station = end if j == steps else start+(end-start)*j/steps
            x, y = position(b if j == steps else a+(b-a)*j/steps)
            dx, dy = x-ox, y-oy
            east, south = c*dx+s*dy, c*dy-s*dx
            if not math.isfinite(east) or not math.isfinite(south):
                raise ValueError('Invalid engine position')
            rows.append((station, east, south))
    return rows


def export_selected(survey, output, origin, yaw):
    import unreal
    source = Path(survey).resolve(strict=True)
    target = Path(output)
    parent = target.parent.resolve(strict=True)
    if (source.drive.upper() != 'V:' or parent.drive.upper() != 'V:'
            or target.suffix.lower() != '.csv' or ':' in target.name):
        raise ValueError('Use a verified V survey and new V CSV')
    points = load(source)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_selected_level_actors()
    if len(actors) != 1:
        raise ValueError('Select exactly one ST_072 actor')
    splines = actors[0].get_components_by_class(unreal.SplineComponent)
    if len(splines) != 1 or splines[0].is_closed_loop():
        raise ValueError('Expected one open road spline')
    road = splines[0]
    if road.get_number_of_spline_points() != len(points):
        raise ValueError('Expected nine west-to-east control points')
    distances = [road.get_distance_along_spline_at_spline_point(i) for i in range(len(points))]

    def position(d):
        v = road.get_location_at_distance_along_spline(d, unreal.SplineCoordinateSpace.WORLD)
        return v.x, v.y

    rows = capture(points, distances, position, origin, yaw)
    with (parent / target.name).open('x', newline='', encoding='utf8') as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    return len(rows)
