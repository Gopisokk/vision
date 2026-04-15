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


