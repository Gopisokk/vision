# Vision — Smart Parking Monitoring & Vehicle Detection

**Vision** is a computer-vision parking occupancy monitoring system built with **Python**, **OpenCV**, and **Ultralytics YOLO**. It analyzes fixed overhead IP/CCTV camera feeds using calibrated polygonal Regions of Interest (ROIs), tracks vehicle movement with ByteTrack, stabilizes occupancy decisions using temporal hysteresis, and serves an interactive web dashboard synchronized with annotated video playback.

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-green.svg)](https://opencv.org/)
[![YOLO](https://img.shields.io/badge/YOLO-Ultralytics-yellow.svg)](https://ultralytics.com/)
[![Flask](https://img.shields.io/badge/Flask-Protected%20Demo-lightgrey.svg)](https://flask.palletsprojects.com/)

---

## Overview

Traditional smart-parking deployments rely on per-space ground sensors or overhead ultrasonic indicators. **Vision** replaces hardware sensors with software-defined virtual parking zones mapped onto existing surveillance camera views:

- **Zero physical modifications**: Parking spaces are defined as JSON polygons (`display_polygon` and detection `polygon`) calibrated directly on reference video frames.
- **Maneuver-resistant occupancy detection**: Rather than flipping state on a single noisy detection, the pipeline waits for a vehicle to settle inside a spot and confirm occupancy over a configurable stability window.
- **Synchronized operator dashboard**: Replays annotated video alongside a live top-down SVG parking map, per-row availability counts, and clickable arrival timestamps.
- **Desktop calibration workbench**: Includes an interactive Tkinter + OpenCV GUI (`manual_lab.py`) for adjusting polygons, zooming into tight areas, and inspecting YOLO detections on any video frame.

---

## Dashboard Previews

### 1. 18-Space IP7 Camera Monitoring (10-Minute Continuous Stream)

Monitors 18 spots organized across three rows (**Zone A**: `A01–A06`, **Zone B**: `B01–B05`, **Zone C**: `C01–C07`) at `1280 × 960` (`4:3`) with an 8-second confirmation rule and camera-clock arrival tracking.

![18-Space IP7 Parking Dashboard](05_RESULTATS_DEMO/dashboard_ip7_screenshot.png)

### 2. 101-Space High-Density 4K Outdoor CCTV Monitoring

Evaluates scalability across 101 outdoor spaces (**Zone A**: 31, **Zone B**: 39, **Zone C**: 31) on a `3840 × 2160` (`4K UHD`) wide-angle camera stream.

![101-Space Outdoor CCTV Dashboard](08_RESULTATS_NOUVELLE_VIDEO/dashboard_cctv_101_screenshot.png)

---

## How the Pipeline Works

```mermaid
flowchart TD
    V["Input Video Stream (.mp4)"] --> D["YOLO Detection + ByteTrack (car, motorcycle, bus, truck)"]
    Z["Calibrated ROI Polygons (.json)"] --> S["Coordinate Scaling & Point-in-Polygon Check"]
    D --> S
    S --> M["PlaceMotion: Stationary Window Check"]
    M --> H["PlaceState: Temporal Hysteresis (libre / occupée / inconnue)"]
    D --> T["PassageCounter: Optional Directional Tripwire"]
    H --> O["Outputs: H.264 Annotated Video + resultats.json"]
    T --> O
    O --> W["RangeHTTPRequestHandler (HTTP 206) / Flask Auth Server"]
    W --> UI["Interactive Web Dashboard & Top-Down SVG Map"]
```

### Core Modules (`03_CODE_PYTHON/parking_demo/`)

| Module | Responsibility |
|---|---|
| `core.py` | Pure-Python geometry & state rules (`inside_polygon` ray-casting, `line_side` cross-product orientation, `PlaceMotion` stationary filter, `PlaceState` temporal hysteresis, and `PassageCounter` tripwire counter). |
| `analyze.py` | Runs `YOLO.track(..., tracker="bytetrack.yaml")` on COCO vehicle classes `[2, 3, 5, 7]`, computes anchor-in-polygon overlaps and aisle moving-vehicle boxes, renders overlays, transcodes MP4 to H.264 (`+faststart`) via `imageio-ffmpeg`, and writes `resultats.json`. |
| `annotate.py` | Lightweight OpenCV click-to-draw tool for creating initial spot polygons and entrance/exit tripwire lines from a video frame. |
| `manual_lab.py` | Full Tkinter desktop calibration studio with zoom, pan, vertex dragging, undo history, observable/non-observable toggles, and live YOLO preview. |
| `render_plan.py` | Generates a static top-down / perspective reference overlay (`plan_18_places.jpg`) from zone JSON coordinates. |
| `server.py` | Custom `RangeHTTPRequestHandler` supporting `HTTP 206 Partial Content` byte ranges so browser video seeking works reliably. |
| `__main__.py` | Unified CLI entry point exposing `annotate`, `analyze`, and `serve` subcommands. |

### Spot States & Temporal Rules

Each monitored space transitions across three confirmed states (plus a visual aisle indicator):

- **Available (`libre` — Green)**: No stationary vehicle confirmed inside the polygon.
- **Occupied (`occupée` — Red)**: A vehicle's bottom-center anchor remains inside the polygon, stabilizes within a pixel tolerance window (`PlaceMotion`, default 2.0 s window), and stays confirmed for `--stable-sec` seconds (e.g. `8.0 s` in the IP7 demo).
- **Unknown (`inconnue` — Yellow)**: Marked `observable: false` in the zone JSON (e.g. heavily occluded spot `C07`).
- **Aisle Traffic (Blue bounding box)**: Vehicles inside `movement_roi` that are not parked inside any spot polygon.

---

## Evaluated Video Benchmarks

| Metric / Setting | Scenario 1: IP7 Camera (18 Spots) | Scenario 2: Outdoor 4K CCTV (101 Spots) |
|---|---|---|
| **Source Video** | `01_VIDEO_SOURCE/video_ip7_10_minutes.mp4` | `01_VIDEO_SOURCE/parking_cctv_vision.mp4` |
| **Zone Config** | `02_POLYGONES/places_18.json` | `02_POLYGONES/places_cctv_101.json` |
| **Resolution** | `1280 × 960` @ 25 FPS (10 min clip) | `3840 × 2160` @ 25/30 FPS (15 s clip) |
| **Capacity Split** | Zone A: 6, Zone B: 5, Zone C: 7 | Zone A: 31, Zone B: 39, Zone C: 31 |
| **Snapshot Counts** | 5 Occupied, 12 Available, 1 Unknown | 22 Occupied, 79 Available, 0 Unknown |
| **Output Directory** | `05_RESULTATS_DEMO/` | `08_RESULTATS_NOUVELLE_VIDEO/` |
| **Local Port / Script** | `8001` (`OUVRIR_TABLEAU_DE_BORD.cmd`) | `8002` (`OUVRIR_NOUVEAU_PARKING.cmd`) |

---

## Project Structure

```text
vision/
├── 01_VIDEO_SOURCE/               # Input MP4 streams for analysis and calibration
├── 02_POLYGONES/                  # Calibrated JSON polygon definitions (18-spot, 101-spot, PKLot ref)
├── 03_CODE_PYTHON/
│   └── parking_demo/              # Core Python package (CLI, detector, GUI lab, HTTP server)
├── 04_INTERFACE_WEB/              # Master HTML/CSS/JS dashboard template
├── 05_RESULTATS_DEMO/             # Precomputed 18-spot IP7 results, video, plan, and dashboard
├── 06_DOCUMENTS/                  # Technical summary PDF and demonstration notes
├── 07_MODELE_YOLO/                # Pretrained Ultralytics YOLO weights (yolo26n.pt)
├── 08_RESULTATS_NOUVELLE_VIDEO/   # Precomputed 101-spot outdoor CCTV results and dashboard
├── 09_HEBERGEMENT_DEMO/           # Password-protected Flask app & Vercel deployment setup
├── docs/                          # Static web mirror for GitHub Pages
├── tests/                         # Unit and data-integrity tests
├── *.cmd                          # Windows one-click setup, dashboard, lab, and demo launchers
├── requirements.txt               # Core Python dependencies
└── README.md
```

---

## Getting Started

### Prerequisites

- **Python 3.13** (or Python 3.10+)
- **Git**

### Installation

```bash
git clone https://github.com/Gopisokk/vision.git
cd vision

python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

On Windows, you can also double-click `INSTALLER_OUTILS.cmd` to create `.venv` and install all dependencies automatically.

---

## Usage

### 1. Serve Precomputed Web Dashboards

Launch the **18-spot IP7 dashboard** on port `8001` (or double-click `OUVRIR_TABLEAU_DE_BORD.cmd`):

```bash
set PYTHONPATH=03_CODE_PYTHON
python -m parking_demo serve --dir 05_RESULTATS_DEMO --port 8001
```

Launch the **101-spot outdoor CCTV dashboard** on port `8002` (or double-click `OUVRIR_NOUVEAU_PARKING.cmd`):

```bash
set PYTHONPATH=03_CODE_PYTHON
python -m parking_demo serve --dir 08_RESULTATS_NOUVELLE_VIDEO --port 8002
```

### 2. Open the Visual Calibration Lab

Inspect YOLO detections, drag polygon vertices, zoom into spaces, and export experimental zone configurations (or double-click `OUVRIR_ATELIER.cmd`):

```bash
set PYTHONPATH=03_CODE_PYTHON
python -m parking_demo.manual_lab
```

### 3. Run Full Video Analysis

Generate annotated video, `resultats.json`, and dashboard assets from scratch:

```bash
set PYTHONPATH=03_CODE_PYTHON
python -m parking_demo analyze \
  --video "01_VIDEO_SOURCE/video_ip7_10_minutes.mp4" \
  --zones "02_POLYGONES/places_18.json" \
  --out-dir "05_RESULTATS_DEMO" \
  --model "07_MODELE_YOLO/yolo26n.pt" \
  --stride 1 \
  --confidence 0.25 \
  --stable-sec 8 \
  --free-stable-sec 8 \
  --recording-start 09:44:46
```

### 4. Protected Cloud Demo (`09_HEBERGEMENT_DEMO/`)

For hosting a login-gated preview (local port `8010` or Vercel serverless):

- Uses `werkzeug.security` (`scrypt`) password hashes via `PARKING_PASSWORD_HASH` and session protection via `SECRET_KEY`.
- Streams `video_annotee.mp4` in authenticated 2 MiB byte-range chunks.
- See [09_HEBERGEMENT_DEMO/README_DEPLOIEMENT.md](09_HEBERGEMENT_DEMO/README_DEPLOIEMENT.md) for deployment instructions.

---

## Running Tests

Verify polygon calibration files, precomputed result integrity, dashboard HTML presence, and core geometric/temporal logic:

```bash
python -m unittest discover -s tests -v
```

---

## Author

- **Gopi Rk** ([@Gopisokk](https://github.com/Gopisokk)) — `gopi030506@gmail.com`
