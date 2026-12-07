"""Small geometry helpers for walking routes. Points are (lat, lng) tuples in degrees."""
import math

EARTH_RADIUS_M = 6_371_000
WALKING_SPEED_MPS = 1.35       # rough average, used only to pre-sort candidates, never shown
STREET_GRID_FACTOR = 1.3       # straight line -> street distance, rough Manhattan-grid factor

# Rough box around the five boroughs; decides NYC mode vs local mode.
NYC_BOUNDS = (40.477, -74.260, 40.918, -73.700)  # south, west, north, east


def haversine_m(a, b):
    lat1, lng1, lat2, lng2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def in_nyc(point):
    south, west, north, east = NYC_BOUNDS
    return south <= point[0] <= north and west <= point[1] <= east


def decode_polyline(encoded):
    """Decode a Google encoded polyline (precision 5) into [(lat, lng), ...]."""
    points, index, lat, lng = [], 0, 0, 0
    while index < len(encoded):
        for is_lng in (False, True):
            shift = result = 0
            while True:
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            delta = ~(result >> 1) if result & 1 else result >> 1
            if is_lng:
                lng += delta
            else:
                lat += delta
        points.append((lat / 1e5, lng / 1e5))
    return points


def encode_polyline(points):
    """Encode [(lat, lng), ...] as a Google polyline; used for fixtures and Places requests."""
    out, prev_lat, prev_lng = [], 0, 0
    for lat, lng in points:
        lat_i, lng_i = round(lat * 1e5), round(lng * 1e5)
        for delta in (lat_i - prev_lat, lng_i - prev_lng):
            value = ~(delta << 1) if delta < 0 else delta << 1
            while value >= 0x20:
                out.append(chr((0x20 | (value & 0x1F)) + 63))
                value >>= 5
            out.append(chr(value + 63))
        prev_lat, prev_lng = lat_i, lng_i
    return "".join(out)


def _to_xy(point, origin):
    """Local flat projection in meters around origin; accurate over a few kilometres."""
    x = math.radians(point[1] - origin[1]) * EARTH_RADIUS_M * math.cos(math.radians(origin[0]))
    y = math.radians(point[0] - origin[0]) * EARTH_RADIUS_M
    return x, y


def _project(point, path):
    """Nearest point on path: (distance_m, segment_index, t, along_m)."""
    if not path:
        raise ValueError("empty path")
    if len(path) == 1:
        return haversine_m(point, path[0]), 0, 0.0, 0.0
    best = None
    along = 0.0
    px, py = _to_xy(point, point)
    for i in range(len(path) - 1):
        ax, ay = _to_xy(path[i], point)
        bx, by = _to_xy(path[i + 1], point)
        dx, dy = bx - ax, by - ay
        seg_len_sq = dx * dx + dy * dy
        t = 0.0 if seg_len_sq == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_len_sq))
        dist = math.hypot(ax + t * dx - px, ay + t * dy - py)
        seg_len = math.sqrt(seg_len_sq)
        if best is None or dist < best[0]:
            best = (dist, i, t, along + t * seg_len)
        along += seg_len
    return best


def distance_to_path_m(point, path):
    """Shortest distance in meters from point to the route line."""
    return _project(point, path)[0]


def progress_along_path_m(point, path):
    """How far along the route (meters from its start) the point's nearest spot lies."""
    return _project(point, path)[3]


def remaining_path(path, current):
    """The part of the route still ahead of current, starting at its nearest spot."""
    _, i, t, _ = _project(current, path)
    if len(path) == 1:
        return list(path)
    a, b = path[i], path[i + 1]
    start = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    rest = list(path[i + 1:])
    if len(rest) > 1 and haversine_m(start, rest[0]) < 1:
        rest = rest[1:]  # current position sits on a vertex; don't repeat it
    return [start, *rest]


def path_length_m(path):
    return sum(haversine_m(path[i], path[i + 1]) for i in range(len(path) - 1))


def sample_path(path, spacing_m):
    """Points every spacing_m along the path, always including both ends."""
    if not path:
        return []
    samples = [path[0]]
    carried = 0.0
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]
        seg = haversine_m(a, b)
        pos = spacing_m - carried
        while pos <= seg:
            t = pos / seg
            samples.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            pos += spacing_m
        carried = (carried + seg) % spacing_m
    if samples[-1] != path[-1]:
        samples.append(path[-1])
    return samples


def estimated_detour_seconds(origin, stop, destination):
    """Straight-line detour estimate, only for ordering candidates before the real routing call."""
    extra_m = haversine_m(origin, stop) + haversine_m(stop, destination) - haversine_m(origin, destination)
    return extra_m * STREET_GRID_FACTOR / WALKING_SPEED_MPS
