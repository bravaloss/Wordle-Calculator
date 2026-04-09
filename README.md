# Wordle Solver

A Python-based Wordle solver that reads your screen in real time and suggests optimal words using letter frequency analysis.

![Wordle Solver](wordle.png)

## Features

- Captures your Wordle game via screenshot
- Detects tile colors (green, yellow, gray) using computer vision
- Applies constraints to filter possible words after each guess
- Suggests the best next word ranked by letter frequency
- GUI with auto-monitoring mode for hands-free assistance
- Supports high-DPI / Retina displays with automatic scaling

## Requirements

- Python 3.7+
- macOS (screen capture permissions required)
- Wordle open and visible on screen

## Setup

1. **Create a virtual environment**

   ```bash
   python3 -m venv wordle_solver_env
   source wordle_solver_env/bin/activate
   ```

2. **Install dependencies**

   ```bash
   pip install pyautogui opencv-python pillow numpy requests PyQt5
   ```

3. **Grant screen recording permission**

   On macOS, go to **System Settings → Privacy & Security → Screen Recording** and enable access for your terminal or Python.

## Usage

```bash
python gui.py
```

1. Click **Set Grid** and capture the top-left and bottom-right corners of the Wordle grid.
2. Click **Analyze** after each guess to get an updated suggestion.
3. Optionally enable **Auto-Monitor** to have the solver check for new rows automatically every 3 seconds.
4. Click **Clear** to reset between games.

## How It Works

1. Takes a full screenshot and crops to the defined grid region.
2. Samples pixel colors from each tile to classify it as green, yellow, gray, or empty.
3. Prompts you to confirm the word played for each completed row.
4. Filters the word list against accumulated constraints (correct positions, present letters, absent letters).
5. Scores remaining candidates by positional letter frequency and returns the top suggestion.

## Files

| File | Description |
|------|-------------|
| `gui.py` | PyQt5 GUI — main entry point |
| `main2.py` | Core solver: screenshot capture, color detection, word filtering |

## Troubleshooting

**Colors not detected correctly** — Verify your Wordle game uses the default color theme. If you have a custom display profile or unusual brightness settings, the color thresholds in `main2.py` may need adjustment.

**Coordinates off after window resize** — Click **Set Grid** again to recapture the grid boundaries.

**PyAutoGUI mouse position returns `nan`** — Check that your terminal has Accessibility permissions under **System Settings → Privacy & Security → Accessibility**.
