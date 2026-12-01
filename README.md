# PineLine Telemetry Analyzer

PineLine Telemetry Analyzer is a Python desktop application for analyzing recorded iRacing telemetry and identifying potential opportunities to improve driver performance. The project combines telemetry processing, vehicle dynamics, interactive visualization, and experimental incident classification to help drivers understand where and why lap time may be lost.

**Status:** Active development — incident detection algorithms are experimental.

## Features

- Import and process iRacing binary telemetry files (`.ibt`).
- Explore telemetry through interactive Matplotlib graphs embedded in a Tkinter interface.
- Examine throttle, brake, steering, vehicle sideslip angle, and lateral acceleration disparity.
- Automatically identify potential driving incidents and display them for further analysis.
- Highlight incidents on the graph and double-click an incident to zoom into the relevant telemetry segment.
- Display lap boundaries and identify incidents by lap number and track position.
- Switch between telemetry views, pan, zoom, and reset the graph.

### Recent development

- **Slide classification:** Investigates sustained differences between measured lateral acceleration and the acceleration predicted from longitudinal velocity and yaw rate.
- **Late-braking classification (prototype):** Examines braking input, changes in lap-time delta rate, and subsequent throttle application to identify possible compromised corner exits.
- **Lap-time delta visualization:** Adds support for examining time gained or lost relative to iRacing's optimal lap; GUI integration is being finalized.
- **Corner detection (prototype):** Uses braking, steering input, and normalized lap distance to estimate corner boundaries from recorded telemetry.

## Telemetry Analysis

### Slide detection

The slide detection algorithm calculates a lateral acceleration residual:

```math
R = |a_y - v_x\omega_z|
```

Where:

- `a_y` is measured lateral acceleration (m/s²).
- `v_x` is longitudinal velocity (m/s).
- `ω_z` is yaw rate (rad/s).
- `R` is the magnitude of the acceleration residual (m/s²).

Under simplified planar vehicle dynamics and consistent coordinate conventions, this residual approximates the magnitude of the rate of change of lateral velocity. A sustained disparity can indicate developing lateral instability, although it is not sufficient to establish that a slide occurred.

The current experimental thresholds are a residual greater than 1 m/s² and a duration greater than 0.2 seconds. Qualifying incidents are classified as potential slides, with the maximum absolute vehicle sideslip angle recorded for further analysis. These thresholds have not yet been validated against labeled telemetry data.

### Late-braking detection

The experimental late-braking algorithm looks for a pattern in which a driver gains time while braking but begins losing time around subsequent throttle application. It uses brake position, throttle position, and `LapDeltaToOptimalLap_DD` to investigate potential corner-entry and corner-exit compromises.

`LapDeltaToOptimalLap_DD` measures the rate of change of the time delta, not accumulated time loss. The accumulated delta (`LapDeltaToOptimalLap`) can be used to evaluate the overall time gained or lost through a segment.

This pattern does not independently establish that the driver braked too late. Reference-lap braking-point comparisons, corner speed, and exit-speed analysis are intended to improve classification reliability.

## Installation

### Requirements

- Python 3 with Tkinter available
- NumPy
- Pandas
- Matplotlib
- pyirsdk (imported in Python as `irsdk`)
- An iRacing `.ibt` telemetry recording for analysis

### Setup

Clone the repository (the URL below assumes the GitHub repository has been renamed to `PineLine-Telemetry-Analyzer`):

```bash
git clone https://github.com/AlexTremblayDev/PineLine-Telemetry-Analyzer.git
cd PineLine-Telemetry-Analyzer
```

Install the Python dependencies:

```bash
python -m pip install numpy pandas matplotlib pyirsdk
```

Launch the application:

```bash
python gui.py
```

On Windows, use `py` instead of `python` if necessary.

### Build a Windows executable

With `gui.py` and `PineLineIcon.ico` in the project directory, install PyInstaller and build the application from PowerShell:

```powershell
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --name "PineLine Telemetry Analyzer" --icon "PineLineIcon.ico" --add-data "PineLineIcon.ico;." gui.py
```

The resulting executable is written to `dist/PineLine Telemetry Analyzer.exe`. Test the executable with a telemetry recording before publishing it to GitHub Releases. If you use a packaged version, you do not normally need to install Python separately.

To use the bundled icon at runtime, resolve its path relative to `gui.py` rather than the current working directory:

```python
from pathlib import Path

homeWindow.title("PineLine Telemetry Analyzer")
homeWindow.iconbitmap(str(Path(__file__).resolve().parent / "PineLineIcon.ico"))
```

This assumes the Tkinter root window is named `homeWindow` and the icon is bundled at the application root.

## Usage

1. Open the application and select an iRacing `.ibt` telemetry file.
2. Load the recorded session for analysis.
3. Select a telemetry graph using the available graph controls.
4. Select a detected incident to highlight its corresponding telemetry segment.
5. Double-click an incident to examine the segment in greater detail.
6. Use the graph navigation tools to explore the data or restore the original view.

Recorded telemetry files are excluded from version control and must be supplied separately.

## Application Architecture

```mermaid
flowchart TD
    A[Recorded iRacing telemetry] --> B[TelemetryReader]
    B --> C[TelemetrySession]
    C --> D[Telemetry processing and calculations]
    D --> E[Incident detection and classification]
    D --> F[Telemetry visualization]
    E --> G[Tkinter interface]
    F --> G
```

The application separates file loading, session-level calculations, incident representation, visualization, and interface logic.

## Project Structure

| File | Purpose |
| --- | --- |
| `gui.py` | Application entry point, graphical interface, and graph interaction |
| `TelemetryReader.py` | Reads and extracts data from iRacing telemetry files |
| `TelemetrySession.py` | Stores session data and performs telemetry analysis |
| `TelemetryGraph.py` or the current graph module | Generates telemetry visualizations |
| `Incident.py` | Defines incident objects and specialized incident types |
| `PineLineIcon.ico` | Maine-inspired application icon |
| `.gitignore` | Excludes local environments, telemetry recordings, and generated files |

## Technologies Used

| Technology | Application |
| --- | --- |
| Python | Application development and analysis algorithms |
| pyirsdk | Reading iRacing binary telemetry |
| NumPy | Numerical calculations and vehicle dynamics analysis |
| Pandas | Telemetry data processing |
| Matplotlib | Interactive data visualization |
| Tkinter | Desktop graphical user interface |
| Git and GitHub | Version control and project management |

## Current Limitations

- Incident classification is heuristic and requires further validation across different cars, circuits, and driving conditions.
- Vehicle banking, roll, gravity, and telemetry noise can influence lateral acceleration measurements.
- Braking and steering patterns may represent intentional driving behavior rather than mistakes.
- Corner detection and late-braking classification are under development.
- The application analyzes recorded telemetry rather than providing live driver coaching.

## Roadmap

- [ ] Validate incident detection thresholds using representative telemetry sessions.
- [ ] Refine slide and late-braking classification.
- [ ] Improve automatic corner identification using recurring patterns across laps.
- [ ] Complete and refine lap-time delta and delta-rate visualization.
- [ ] Compare braking points, minimum corner speeds, throttle application, and exit speeds against reference laps.
- [ ] Expand incident classification to additional driving behaviors.
- [ ] Add automated tests for telemetry processing and incident detection.
- [ ] Improve the user interface and session analysis workflow.

## Project Motivation

The PineLine name and pine-tree-and-star icon are inspired by Maine, with a reference to the racing line.

My long-term goal is to work in motorsport as a data analyst or telemetry engineer, helping racing teams understand vehicle performance and improve their competitiveness. I developed this project to gain practical experience in software engineering, numerical analysis, data visualization, and the interpretation of racing telemetry.

The goal is to develop a tool that goes beyond displaying telemetry by helping drivers identify and investigate the behaviors that may affect their lap times.

## Author

Alex Tremblay — [GitHub](https://github.com/AlexTremblayDev)

This is an independent project and is not affiliated with or endorsed by iRacing.
