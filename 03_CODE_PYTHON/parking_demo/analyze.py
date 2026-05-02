"""Run YOLO on a recorded video and publish a browser-ready demonstration."""

import json
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from .core import PassageCounter, PlaceMotion, PlaceState


def load_zones(path: Path, width: int, height: int) -> dict:
    config = json.loads(path.read_text(encoding="utf-8"))
    original_w = int(config["reference_width"])
    original_h = int(config["reference_height"])
    if original_w <= 0 or original_h <= 0:
        raise ValueError("Dimensions de référence invalides")
    if not config.get("places"):
        raise ValueError("Aucune place définie. Lance d'abord la commande annotate.")
    factor_x, factor_y = width / original_w, height / original_h

    def scale(point):
        return [round(point[0] * factor_x), round(point[1] * factor_y)]

    seen = set()
    places = []
    for place in config["places"]:
        name = str(place["id"]).strip()
        polygon = place.get("polygon")
        observable = bool(place.get("observable", True))
        if not name or name in seen or (polygon is None and observable) or (polygon is not None and len(polygon) < 3):
            raise ValueError(f"Place invalide ou doublon : {name}")
        seen.add(name)
        # A display contour may differ from its detection area when needed.
        display_polygon = place.get("display_polygon", polygon)
        if display_polygon is not None and len(display_polygon) < 3:
            raise ValueError(f"Contour affiché invalide : {name}")
        places.append({"id": name, "polygon": [scale(p) for p in polygon] if polygon is not None else None,
                       "display_polygon": [scale(p) for p in display_polygon] if display_polygon is not None else None,
                       "observable": observable})
    passage = config.get("passage")
    if passage:
        passage = {"start": scale(passage["start"]), "end": scale(passage["end"]), "enter_side": passage["enter_side"]}
        if passage["start"] == passage["end"] or passage["enter_side"] not in {"positive", "negative"}:
            raise ValueError("Ligne de passage invalide")
    movement_roi = config.get("movement_roi")
    if movement_roi is not None:
        if len(movement_roi) < 3:
            raise ValueError("Zone de circulation invalide")
        movement_roi = [scale(p) for p in movement_roi]
    return {"places": places, "passage": passage, "movement_roi": movement_roi}


