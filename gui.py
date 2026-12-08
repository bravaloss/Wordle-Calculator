# gui.py — uses main2 color detection, shows Wordle-style EMOJIS.

import sys
import math
from PyQt5.QtCore import pyqtSignal, QTimer, Qt, QSettings, QVariantAnimation, QEasingCurve
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton,
    QLabel, QTextEdit, QHBoxLayout, QMessageBox, QFrame,
    QInputDialog
)
from PyQt5.QtGui import QFont, QColor, QPalette, QIcon, QPainter, QPen
import pyautogui
import cv2
import numpy as np
try:
    from main2 import WordleSolver
except ImportError:
    from keyboard_wordle_solver import WordleSolver


# ─── Wordle's actual color palette ───
C = {
    "bg":        "#121213",
    "surface":   "#1a1a1b",
    "border":    "#3a3a3c",
    "typed":     "#565758",   # outline of a filled, unrevealed tile
    "tile_bg":   "#272729",
    "green":     "#538d4e",
    "yellow":    "#b59f3b",
    "text":      "#d7dadc",
    "text_sub":  "#818384",
    "white":     "#ffffff",
    "error":     "#c23616",
}

FONT = "Segoe UI"
MONO = "Consolas"

STYLESHEET = f"""
    QWidget {{
        background-color: {C['bg']};
        color: {C['text']};
        font-family: '{FONT}', sans-serif;
        font-size: 13px;
    }}
    QLabel {{
        background: transparent;
        border: none;
    }}
    QPushButton {{
        background-color: {C['surface']};
        color: {C['text']};
        border: 1px solid {C['border']};
        border-radius: 4px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background-color: {C['border']};
    }}
    QPushButton:pressed {{
        background-color: {C['tile_bg']};
    }}
    QPushButton:disabled {{
        color: {C['text_sub']};
        border-color: {C['surface']};
    }}
    QPushButton#primary {{
        background-color: {C['green']};
        color: {C['white']};
        border: none;
        font-weight: 600;
    }}
    QPushButton#primary:hover {{
        background-color: #5a9a54;
    }}
    QTextEdit {{
        background-color: {C['tile_bg']};
        color: {C['text']};
        border: 1px solid {C['border']};
        border-radius: 4px;
        padding: 6px;
        font-family: '{MONO}', monospace;
        font-size: 13px;
        selection-background-color: {C['green']};
    }}
"""


class CoordinateSelector(QWidget):
    coordinates_selected = pyqtSignal(tuple)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Grid Corners")
        self.setFixedSize(460, 230)
        self.setStyleSheet(STYLESHEET)

        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        self.instruction_label = QLabel("Step 1: Move cursor to top-left of first tile")
        self.instruction_label.setFont(QFont(FONT, 12, QFont.Bold))
        self.instruction_label.setStyleSheet(f"color: {C['white']};")
        layout.addWidget(self.instruction_label)

        self.position_label = QLabel("Cursor: (0, 0)")
        self.position_label.setFont(QFont(MONO, 11))
        self.position_label.setStyleSheet(f"color: {C['text_sub']};")
        layout.addWidget(self.position_label)

        self.shortcut_label = QLabel("Press SPACE to capture")
        self.shortcut_label.setFont(QFont(FONT, 13, QFont.Bold))
        self.shortcut_label.setAlignment(Qt.AlignCenter)
        self.shortcut_label.setStyleSheet(f"""
            color: {C['green']};
            padding: 12px;
            background: {C['surface']};
            border: 2px solid {C['green']};
            border-radius: 4px;
        """)
        layout.addWidget(self.shortcut_label)

        btn_row = QHBoxLayout()
        self.capture_btn = QPushButton("Capture")
        self.capture_btn.setObjectName("primary")
        self.capture_btn.clicked.connect(self.capture_position)
        btn_row.addWidget(self.capture_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.close)
        btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)

        self.setLayout(layout)
        self.positions = []
        self.current_step = 0

        self.mouse_timer = QTimer()
        self.mouse_timer.timeout.connect(self.update_mouse_position)
        self.mouse_timer.start(80)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()

    def update_mouse_position(self):
        try:
            x, y = pyautogui.position()
            if x is None or y is None or str(x) == 'nan' or str(y) == 'nan':
                self.position_label.setText("Cursor: (detecting...)")
                return
            self.position_label.setText(f"Cursor: ({int(float(x))}, {int(float(y))})")
        except Exception:
            self.position_label.setText("Cursor: error")

    def capture_position(self):
        try:
            x, y = pyautogui.position()
            if x is None or y is None or str(x) == 'nan' or str(y) == 'nan':
                raise ValueError("Invalid mouse position")
            self.positions.append((int(float(x)), int(float(y))))

            if self.current_step == 0:
                self.current_step = 1
                self.instruction_label.setText("Step 2: Move cursor to bottom-right of last tile")
                self.shortcut_label.setText("Press SPACE to finish")
                self.shortcut_label.setStyleSheet(f"""
                    color: {C['yellow']};
                    padding: 12px;
                    background: {C['surface']};
                    border: 2px solid {C['yellow']};
                    border-radius: 4px;
                """)
            else:
                self.coordinates_selected.emit((self.positions[0], self.positions[1]))
                self.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to capture position: {e}")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            self.capture_position()
        elif event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        self.mouse_timer.stop()
        event.accept()


class ConstraintsPanel(QFrame):
    """Shows solver constraints as Wordle-style letter tiles."""

    TILE = 30       # green / yellow tile size
    SMALL = 24      # gray tile size

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("constraints")
        self.setStyleSheet(f"""
            QFrame#constraints {{
                background-color: {C['surface']};
                border: 1px solid {C['border']};
                border-radius: 6px;
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(8)

        self.green_row = self._make_row(layout, "Correct")
        self.yellow_row = self._make_row(layout, "Present")
        self.gray_row = self._make_row(layout, "Absent")
        self.clear()

    def _make_row(self, parent_layout, title):
        row = QHBoxLayout()
        row.setSpacing(4)
        lbl = QLabel(title)
        lbl.setFixedWidth(64)
        lbl.setFont(QFont(FONT, 10, QFont.Bold))
        lbl.setStyleSheet(f"color: {C['text_sub']};")
        row.addWidget(lbl)
        tiles = QHBoxLayout()
        tiles.setSpacing(4)
        row.addLayout(tiles)
        row.addStretch()
        parent_layout.addLayout(row)
        return tiles

    @staticmethod
    def _clear_layout(layout):
        while layout.count():
            w = layout.takeAt(0).widget()
            if w is not None:
                w.hide()
                w.deleteLater()

    def _tile(self, letter, bg, size, border=None, fg=None, tooltip=None):
        t = QLabel(letter)
        t.setFixedSize(size, size)
        t.setAlignment(Qt.AlignCenter)
        t.setFont(QFont(FONT, 13 if size >= self.TILE else 11, QFont.Bold))
        t.setStyleSheet(
            f"background-color: {bg}; color: {fg or C['white']};"
            f"border: 2px solid {border or bg}; border-radius: 3px;")
        if tooltip:
            t.setToolTip(tooltip)
        return t

    def _placeholder(self, layout, text):
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color: {C['border']}; font-style: italic;")
        layout.addWidget(lbl)

    def clear(self):
        self.update_constraints({'green': {}, 'yellow': set(), 'gray': set(),
                                 'yellow_positions': {}})

    def update_constraints(self, c):
        for layout in (self.green_row, self.yellow_row, self.gray_row):
            self._clear_layout(layout)

        green = c.get('green', {})
        for pos in range(5):
            if pos in green:
                self.green_row.addWidget(self._tile(
                    green[pos].upper(), C['green'], self.TILE,
                    tooltip=f"{green[pos].upper()} is in position {pos + 1}"))
            else:
                self.green_row.addWidget(self._tile(
                    "", "transparent", self.TILE, border=C['border']))

        yellow = sorted(c.get('yellow', set()))
        bad_pos = c.get('yellow_positions', {})
        if yellow:
            for letter in yellow:
                excluded = sorted(p + 1 for p in bad_pos.get(letter, ()))
                tip = f"{letter.upper()} is in the word"
                if excluded:
                    tip += f", not in position {', '.join(map(str, excluded))}"
                self.yellow_row.addWidget(self._tile(
                    letter.upper(), C['yellow'], self.TILE, tooltip=tip))
        else:
            self._placeholder(self.yellow_row, "none yet")

        gray = sorted(c.get('gray', set()))
        if gray:
            for letter in gray:
                self.gray_row.addWidget(self._tile(
                    letter.upper(), C['border'], self.SMALL, fg=C['text_sub']))
        else:
            self._placeholder(self.gray_row, "none yet")


class FlipTile(QWidget):
    """One board tile, painted by hand so it can do Wordle's reveal flip:
    it squashes to a line, switches to its color at the halfway point, and
    opens back up."""

    FLIP_MS = 450

    def __init__(self, size, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.state = ("", None, C['border'])  # letter, fill color, border color
        self.front = None                      # state shown during the first half of a flip
        self.t = 1.0                           # flip progress, 0..1

        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setDuration(self.FLIP_MS)
        self.anim.setEasingCurve(QEasingCurve.InOutQuad)
        self.anim.valueChanged.connect(self._step)
        self.anim.finished.connect(self._done)

        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.anim.start)

    def set_state(self, letter, fill, border, flip=False, delay=0):
        new = (letter, fill, border)
        if new == self.state and not flip:
            return
        self.delay.stop()
        self.anim.stop()
        if flip:
            # Before flipping, show the letter in an outlined tile
            self.front = (letter, None, C['typed'])
            self.t = 0.0
            self.delay.start(delay)
        else:
            self.front = None
            self.t = 1.0
        self.state = new
        self.update()

    def _step(self, value):
        self.t = value
        self.update()

    def _done(self):
        self.front = None
        self.t = 1.0
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.front is not None:
            letter, fill, border = self.front if self.t < 0.5 else self.state
            squash = max(abs(math.cos(math.pi * self.t)), 0.02)
        else:
            letter, fill, border = self.state
            squash = 1.0

        w, h = self.width(), self.height()
        p.translate(w / 2, h / 2)
        p.scale(1, squash)
        p.translate(-w / 2, -h / 2)

        rect = self.rect().adjusted(1, 1, -1, -1)
        if fill:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(fill))
        else:
            p.setPen(QPen(QColor(border), 2))
            p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rect, 2, 2)

        if letter:
            p.setPen(QColor(C['white']))
            p.setFont(QFont(FONT, 10, QFont.Bold))
            p.drawText(rect, Qt.AlignCenter, letter)


class GameBoardPanel(QFrame):
    """Mini Wordle board. A row stays as outlined tiles until it's been
    analyzed, then flips tile by tile to reveal its colors, like Wordle."""

    ROWS, COLS, TILE = 6, 5, 21
    STAGGER_MS = 250   # delay between neighbouring tiles starting their flip
    FILL = {'green': C['green'], 'yellow': C['yellow'], 'gray': C['border']}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("board")
        self.setStyleSheet(f"""
            QFrame#board {{
                background-color: {C['surface']};
                border: 1px solid {C['border']};
                border-radius: 6px;
            }}
        """)
        self.setFixedHeight(150)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 6, 8, 6)
        outer.setSpacing(3)
        outer.addStretch()

        self.tiles = []
        for _ in range(self.ROWS):
            row = QHBoxLayout()
            row.setSpacing(3)
            row.addStretch()
            tiles = []
            for _ in range(self.COLS):
                t = FlipTile(self.TILE)
                row.addWidget(t)
                tiles.append(t)
            row.addStretch()
            outer.addLayout(row)
            self.tiles.append(tiles)
        outer.addStretch()
        self.revealed = set()

    def clear(self):
        self.revealed = set()
        for tiles in self.tiles:
            for tile in tiles:
                tile.set_state("", None, C['border'])

    def update_board(self, game_state, row_words, analyzed=()):
        """analyzed: rows the solver has finished with. Rows that just joined
        it flip in order, one tile after another."""
        has_colors = lambda r: r < len(game_state) and any(
            color in self.FILL for color in game_state[r])
        now = {r for r in analyzed if has_colors(r)}
        new_rows = sorted(now - self.revealed)

        for r, tiles in enumerate(self.tiles):
            colors = game_state[r] if r < len(game_state) else []
            word = (row_words.get(r) or "").upper()
            for c, tile in enumerate(tiles):
                letter = word[c] if c < len(word) else ""
                fill = self.FILL.get(colors[c]) if c < len(colors) else None
                if r in now:
                    flip = r in new_rows
                    delay = (new_rows.index(r) * self.COLS + c) * self.STAGGER_MS if flip else 0
                    tile.set_state(letter, fill, fill or C['border'], flip=flip, delay=delay)
                elif fill:
                    # Played but not analyzed yet: outlined, waiting to flip
                    tile.set_state(letter, None, C['typed'])
                else:
                    tile.set_state("", None, C['border'])
        self.revealed = now


class WordleGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.solver = WordleSolver()
        self.processed_rows = set()
        self.row_words = {}

        self.settings = QSettings("WordleSolver", "WordleSolver")
        self.solver.grid_region = self.load_grid_region()

        self.coordinate_selector = None
        self.init_ui()

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_game_state)

        self.solver.key_logger.start_monitoring()

    @staticmethod
    def legend():
        return {
            'green':  '🟩',
            'yellow': '🟨',
            'gray':   '⬛',
            'empty':  '⬜'
        }

    def color_row_to_emoji(self, row_colors):
        lg = self.legend()
        return ' '.join(lg.get(c, '❓') for c in row_colors)

    def _sep(self):
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background-color: {C['border']};")
        return line

    def init_ui(self):
        self.setWindowTitle("Wordle Solver")
        self.setMinimumSize(680, 600)
        self.resize(720, 640)
        self.setStyleSheet(STYLESHEET)
        self.setWindowIcon(QIcon("/Users/bravalos/Pictures/wordle.png"))

        root = QVBoxLayout()
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(0)

        # Title
        title = QLabel("Wordle Solver")
        title.setFont(QFont(FONT, 20, QFont.Bold))
        title.setStyleSheet(f"color: {C['white']};")
        root.addWidget(title)

        credit = QLabel("by Ben")
        credit.setFont(QFont(FONT, 11))
        credit.setStyleSheet(f"color: {C['text_sub']};")
        root.addWidget(credit)
        root.addSpacing(12)
        root.addWidget(self._sep())
        root.addSpacing(14)

        # Grid coordinates
        coord_row = QHBoxLayout()
        coord_row.setSpacing(8)
        self.coord_btn = QPushButton("Set Grid")
        self.coord_btn.clicked.connect(self.set_coordinates)
        coord_row.addWidget(self.coord_btn)

        self.coord_status = QLabel(self.grid_label(self.solver.grid_region))
        self.coord_status.setFont(QFont(MONO, 11))
        self.coord_status.setStyleSheet(f"color: {C['text_sub']}; padding-left: 8px;")
        coord_row.addWidget(self.coord_status)
        coord_row.addStretch()
        root.addLayout(coord_row)
        root.addSpacing(14)

        # Controls
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(8)

        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.setObjectName("primary")
        self.analyze_btn.clicked.connect(self.analyze_once)
        ctrl_row.addWidget(self.analyze_btn)

        self.start_monitoring_btn = QPushButton("Auto-Monitor")
        self.start_monitoring_btn.clicked.connect(self.start_monitoring)
        ctrl_row.addWidget(self.start_monitoring_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self.stop_monitoring)
        self.stop_btn.setEnabled(False)
        ctrl_row.addWidget(self.stop_btn)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear_history)
        ctrl_row.addWidget(self.clear_btn)

        root.addLayout(ctrl_row)
        root.addSpacing(16)

        # Suggestion
        self.next_word_label = QLabel("---")
        self.next_word_label.setFont(QFont(MONO, 32, QFont.Bold))
        self.next_word_label.setStyleSheet(f"color: {C['green']}; letter-spacing: 10px;")
        root.addWidget(self.next_word_label)

        self.status_label = QLabel("Ready — click Analyze to start")
        self.status_label.setFont(QFont(FONT, 11))
        self.status_label.setStyleSheet(f"color: {C['text_sub']};")
        root.addWidget(self.status_label)
        root.addSpacing(14)
        root.addWidget(self._sep())
        root.addSpacing(14)

        # Game state + Possible words
        panels = QHBoxLayout()
        panels.setSpacing(12)

        left_col = QVBoxLayout()
        left_col.setSpacing(4)
        lbl1 = QLabel("Game State")
        lbl1.setFont(QFont(FONT, 10, QFont.Bold))
        lbl1.setStyleSheet(f"color: {C['text_sub']};")
        left_col.addWidget(lbl1)
        self.game_state_box = GameBoardPanel()
        left_col.addWidget(self.game_state_box)
        panels.addLayout(left_col)

        right_col = QVBoxLayout()
        right_col.setSpacing(4)
        lbl2 = QLabel("Possible Words")
        lbl2.setFont(QFont(FONT, 10, QFont.Bold))
        lbl2.setStyleSheet(f"color: {C['text_sub']};")
        right_col.addWidget(lbl2)
        self.possible_words_box = QTextEdit()
        self.possible_words_box.setReadOnly(True)
        self.possible_words_box.setMaximumHeight(150)
        right_col.addWidget(self.possible_words_box)
        panels.addLayout(right_col)

        root.addLayout(panels)
        root.addSpacing(12)

        # Constraints
        lbl3 = QLabel("Constraints")
        lbl3.setFont(QFont(FONT, 10, QFont.Bold))
        lbl3.setStyleSheet(f"color: {C['text_sub']};")
        root.addWidget(lbl3)
        root.addSpacing(4)
        self.constraints_box = ConstraintsPanel()
        root.addWidget(self.constraints_box)

        self.setLayout(root)

    # ── Coordinates ──
    # Last "Set Grid" result is remembered between launches (QSettings).
    # DEFAULT_GRID is only used on first launch, before Set Grid has been run.
    DEFAULT_GRID = {'left': 1886, 'top': 446, 'width': 748, 'height': 904}

    def load_grid_region(self):
        region = {}
        for key, default in self.DEFAULT_GRID.items():
            try:
                region[key] = int(self.settings.value(f"grid/{key}", default))
            except (TypeError, ValueError):
                return dict(self.DEFAULT_GRID)
        return region

    def save_grid_region(self, region):
        for key in self.DEFAULT_GRID:
            self.settings.setValue(f"grid/{key}", int(region[key]))
        self.settings.sync()

    @staticmethod
    def grid_label(region):
        return f"{region['left']}, {region['top']} — {region['width']} x {region['height']}"

    def set_coordinates(self):
        try:
            pos = pyautogui.position()
            if pos is None or str(pos[0]) == 'nan' or str(pos[1]) == 'nan':
                raise ValueError("PyAutoGUI mouse detection not working")
            self.coordinate_selector = CoordinateSelector(self)
            self.coordinate_selector.coordinates_selected.connect(self.on_raw_points_selected)
            self.coordinate_selector.show()
            self.status_label.setText("Capture top-left, then bottom-right...")
        except Exception as e:
            QMessageBox.critical(
                self, "PyAutoGUI Error",
                f"Mouse detection failed: {e}\nCheck Accessibility permissions / display scaling."
            )

    def on_raw_points_selected(self, raw_points):
        try:
            (x1_log, y1_log), (x2_log, y2_log) = raw_points
            screen_size = pyautogui.size()
            screenshot = pyautogui.screenshot()
            img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            real_h, real_w = img.shape[:2]

            scale_x = real_w / screen_size.width
            scale_y = real_h / screen_size.height

            left   = int(x1_log * scale_x)
            top    = int(y1_log * scale_y)
            right  = int(x2_log * scale_x)
            bottom = int(y2_log * scale_y)

            if left >= right or top >= bottom:
                raise ValueError("Bad order: top-left must be before bottom-right")
            if left < 0 or top < 0 or right > real_w or bottom > real_h:
                raise ValueError("Coordinates outside screen bounds")

            self.solver.grid_region = {
                'left': left, 'top': top,
                'width': right - left, 'height': bottom - top
            }
            self.save_grid_region(self.solver.grid_region)
            self.coord_status.setText(self.grid_label(self.solver.grid_region))
            self.status_label.setText("Coordinates set")
            game_state = self.solver.read_game_state(img, self.solver.grid_region)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to set coordinates:\n{str(e)}")
            self.status_label.setText("Failed to set coordinates")

    # ── Analysis ──
    def analyze_once(self):
        try:
            self.status_label.setText("Analyzing...")
            QApplication.processEvents()

            screenshot = self.solver.take_screenshot()
            game_state = self.solver.read_game_state(screenshot, self.solver.grid_region)
            self.display_game_state(game_state)

            completed_rows = self.solver.get_completed_rows(game_state)
            if not completed_rows:
                self.status_label.setText("No completed rows — play a word first")
                self.next_word_label.setText("---")
                self.next_word_label.setStyleSheet(f"color: {C['text_sub']}; letter-spacing: 10px;")
                return

            new_rows = [row for row in completed_rows if row not in self.processed_rows]
            if new_rows:
                self.prompt_for_words(new_rows, game_state)
                self.processed_rows.update(new_rows)

            possible = self.solver.get_possible_words()
            if possible:
                suggestion = self.solver.suggest_best_word(possible)
                self.next_word_label.setText(suggestion.upper())
                self.next_word_label.setStyleSheet(f"color: {C['green']}; letter-spacing: 10px;")
                self.update_displays(game_state, possible)
                self.status_label.setText(f"{len(possible)} possible words remaining")
            else:
                self.next_word_label.setText("---")
                self.next_word_label.setStyleSheet(f"color: {C['error']}; letter-spacing: 10px;")
                self.status_label.setText("No possible words found")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Analysis failed:\n{str(e)}")
            self.status_label.setText("Analysis failed")

    def prompt_for_words(self, completed_rows, game_state):
        screenshot = self.solver.take_screenshot()
        valid = set(self.solver.possible_words)

        # The key logger only knows words typed since the app started, so if
        # the game was already in progress its first word isn't row 0. Words
        # typed most recently belong to the most recently completed rows, so
        # line them up from the end.
        all_completed = self.solver.get_completed_rows(game_state)
        logged = [w for w in self.solver.key_logger.words_played if w in valid]
        logged = logged[-len(all_completed):] if all_completed else []
        offset = len(all_completed) - len(logged)
        logged_by_row = {all_completed[offset + i]: w for i, w in enumerate(logged)}

        for row_num in completed_rows:

            # 1. Try OCR from the grid (rejected unless it's a real word,
            #    so a misread letter can't silently corrupt the constraints)
            try:
                word = self.solver.read_row_word(screenshot, self.solver.grid_region, row_num)
            except Exception:
                word = None  # e.g. Tesseract not installed
            if word not in valid:
                word = None

            # 2. Fall back to key logger
            if not word:
                word = logged_by_row.get(row_num)

            # 3. Fall back to manual input
            if not word:
                color_str = self.color_row_to_emoji(game_state[row_num])
                # Pause the key logger so typing in this dialog isn't
                # recorded as a word played in the game
                logger = self.solver.key_logger
                was_monitoring = logger.monitoring
                logger.monitoring = False
                text, ok = QInputDialog.getText(
                    self, f'Row {row_num + 1}',
                    f'{color_str}\n\nWhat word did you play in row {row_num + 1}?')
                logger.current_word = ""
                logger.monitoring = was_monitoring
                word = (text or "").upper().strip() or None

            if word and len(word) == 5:
                self.row_words[row_num] = word
                self.solver.update_constraints(word, game_state[row_num])
            self.processed_rows.add(row_num)  # row is analyzed: the board flips it

        self.display_game_state(game_state)

        possible = self.solver.get_possible_words()
        if possible:
            suggestion = self.solver.suggest_best_word(possible)
            self.next_word_label.setText(suggestion.upper())
            self.next_word_label.setStyleSheet(f"color: {C['green']}; letter-spacing: 10px;")
            self.update_displays(game_state, possible)
            self.status_label.setText(f"{len(possible)} possible words remaining")
        else:
            self.next_word_label.setText("---")
            self.next_word_label.setStyleSheet(f"color: {C['error']}; letter-spacing: 10px;")
            self.status_label.setText("No possible words — check inputs")

    def start_monitoring(self):
        self.timer.start(3000)
        self.start_monitoring_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.status_label.setText("Auto-monitoring every 3s...")

    def stop_monitoring(self):
        self.timer.stop()
        self.start_monitoring_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.status_label.setText("Monitoring stopped")

    def update_game_state(self):
        try:
            screenshot = self.solver.take_screenshot()
            game_state = self.solver.read_game_state(screenshot, self.solver.grid_region)
            self.display_game_state(game_state)

            if self.solver.check_if_won(game_state):
                self.next_word_label.setText("SOLVED")
                self.next_word_label.setStyleSheet(f"color: {C['green']}; letter-spacing: 10px;")
                self.stop_monitoring()
                return

            completed_rows = self.solver.get_completed_rows(game_state)
            new_rows = [r for r in completed_rows if r not in self.processed_rows]
            if new_rows:
                self.prompt_for_words(new_rows, game_state)
                self.processed_rows.update(new_rows)

        except Exception as e:
            self.status_label.setText(f"Update error: {str(e)[:40]}")

    def display_game_state(self, game_state):
        self.game_state_box.update_board(game_state, self.row_words, self.processed_rows)

    def update_displays(self, game_state, possible_words):
        self.display_game_state(game_state)
        words_text = '\n'.join(possible_words[:50])
        if len(possible_words) > 50:
            words_text += f"\n... +{len(possible_words) - 50} more"
        self.possible_words_box.setPlainText(words_text)

        self.constraints_box.update_constraints(self.solver.current_constraints)

    def closeEvent(self, event):
        self.solver.key_logger.stop_monitoring()
        event.accept()

    def clear_history(self):
        self.solver.reset_constraints()
        self.processed_rows.clear()
        self.row_words.clear()
        self.solver.key_logger.clear_words()
        self.next_word_label.setText("---")
        self.next_word_label.setStyleSheet(f"color: {C['text_sub']}; letter-spacing: 10px;")
        self.game_state_box.clear()
        self.possible_words_box.clear()
        self.constraints_box.clear()
        self.status_label.setText("Cleared — ready for new game")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setWindowIcon(QIcon("/Users/bravalos/Pictures/wordle.png"))

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(C['bg']))
    palette.setColor(QPalette.WindowText, QColor(C['text']))
    palette.setColor(QPalette.Base, QColor(C['tile_bg']))
    palette.setColor(QPalette.AlternateBase, QColor(C['surface']))
    palette.setColor(QPalette.Text, QColor(C['text']))
    palette.setColor(QPalette.Button, QColor(C['surface']))
    palette.setColor(QPalette.ButtonText, QColor(C['text']))
    palette.setColor(QPalette.Highlight, QColor(C['green']))
    palette.setColor(QPalette.HighlightedText, QColor(C['white']))
    app.setPalette(palette)

    try:
        window = WordleGUI()
        window.show()
        sys.exit(app.exec_())
    except Exception as e:
        print(f"Failed to start GUI: {e}")
        print("Make sure PyQt5 is installed: pip install PyQt5")


if __name__ == "__main__":
    main()
