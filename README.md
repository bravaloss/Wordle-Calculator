# Wordle Calculator

A Python-based Wordle solver that reads your screen and suggests optimal moves.

## Setup

### Create a virtual environment (recommended)

```bash
python3 -m venv wordle_solver_env
source wordle_solver_env/bin/activate  # On Windows:
wordle_solver_env\Scripts\activate

Install dependencies

pip install pyautogui opencv-python pillow numpy requests

Usage

python main2.py

Choose option 2 to use saved coordinates for quick solving.
How it works

    Takes screenshots of your Wordle game

    Detects tile colors (green, yellow, gray, empty)

    Updates word constraints based on feedback

    Suggests optimal next words using letter frequency analysis

Files

    main2.py - Main solver with screen detection

    coordinate_finder.py - Standalone coordinate detection

    final_calibrator.py - Color calibration tool

    debug_wordle.py - Debug color detection

    test_main_solver.py - Test solver components

Requirements

    Python 3.7+

    Screen access permissions (macOS will prompt)

    Wordle game visible on screen

Notes

    Works with default Wordle color scheme

    Coordinates are auto-detected on first run

    Color values are calibrated for different displays

    Supports high-DPI displays with automatic scaling

Troubleshooting

If colors aren't detected correctly, run:

python final_calibrator.py

to recalibrate for your display.

