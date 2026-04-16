"""Geometry and temporal rules, independent of OpenCV and YOLO."""

from dataclasses import dataclass, field
from collections import deque
from math import hypot


def inside_polygon(point: tuple[float, float], polygon: list[list[float]]) -> bool:
    """Ray casting; points on an edge are treated as inside."""
    x, y = point
    if len(polygon) < 3:
        return False
    found = False
    for i, a in enumerate(polygon):
        b = polygon[(i + 1) % len(polygon)]
        ax, ay = a
        bx, by = b
        cross = (x - ax) * (by - ay) - (y - ay) * (bx - ax)
        if abs(cross) < 1e-6 and min(ax, bx) <= x <= max(ax, bx) and min(ay, by) <= y <= max(ay, by):
            return True
        if (ay > y) != (by > y):
            intercept = ax + (y - ay) * (bx - ax) / (by - ay)
            if x < intercept:
                found = not found
    return found


def line_side(point: tuple[float, float], start: list[float], end: list[float]) -> int:
    """Return -1, 0, or +1 relative to a directed line."""
    value = (end[0] - start[0]) * (point[1] - start[1]) - (end[1] - start[1]) * (point[0] - start[0])
    return (value > 0) - (value < 0)


@dataclass
class PlaceState:
    current: str = "inconnue"
    candidate: str | None = None
    candidate_since: float = 0.0

    def update(self, observed: str, time_seconds: float, stable_seconds: float,
               free_stable_seconds: float | None = None,
               observed_since: float | None = None) -> str:
        if observed not in {"libre", "occupée", "inconnue"}:
            raise ValueError(f"État invalide : {observed}")
        if observed == "inconnue":
            self.current = "inconnue"
            self.candidate = None
            return self.current
        if observed != self.candidate:
            self.candidate = observed
            self.candidate_since = observed_since if observed_since is not None else time_seconds
        required = (free_stable_seconds if observed == "libre" and self.current == "occupée"
                    and free_stable_seconds is not None
                    else stable_seconds)
        if time_seconds - self.candidate_since >= required:
            self.current = observed
        return self.current


