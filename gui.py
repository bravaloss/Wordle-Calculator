# gui.py — uses main2 color detection as-is, shows Wordle-style EMOJIS,
# and saves a red-border preview image after setting coordinates.

import sys
from PyQt5.QtCore import pyqtSignal, QTimer, Qt
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton,
    QLabel, QTextEdit, QHBoxLayout, QMessageBox
)
from PyQt5.QtGui import QFont
import pyautogui
import cv2
import numpy as np
import datetime

# Use the solver from main2 (UNTOUCHED color detection)
try:
    from main2 import WordleSolver
except ImportError:
    from keyboard_wordle_solver import WordleSolver


class CoordinateSelector(QWidget):
    """Pick grid bounds by capturing TOP-LEFT and BOTTOM-RIGHT (logical coords).
       WordleGUI will do the scaling + preview like main2."""
    coordinates_selected = pyqtSignal(tuple)  # ((x1,y1), (x2,y2)) in logical screen coords

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Grid Corners - SPACE to capture")
        self.setGeometry(100, 100, 520, 240)

        layout = QVBoxLayout()
        self.instruction_label = QLabel("Step 1: Move to TOP-LEFT of first tile, press SPACE")
        self.instruction_label.setFont(QFont("Arial", 12))
        layout.addWidget(self.instruction_label)

        self.position_label = QLabel("Mouse position: (0, 0)")
        self.position_label.setFont(QFont("Arial", 11))
        layout.addWidget(self.position_label)

        self.shortcut_label = QLabel("Press SPACE to capture position")
        self.shortcut_label.setFont(QFont("Arial", 14, QFont.Bold))
        self.shortcut_label.setStyleSheet(
            "color: green; padding: 10px; background:#f0f0f0; border:2px solid green; border-radius:6px;"
        )
        layout.addWidget(self.shortcut_label)

        self.capture_btn = QPushButton("Or Click Here to Capture")
        self.capture_btn.clicked.connect(self.capture_position)
        layout.addWidget(self.capture_btn)

        self.cancel_btn = QPushButton("Cancel (ESC)")
        self.cancel_btn.clicked.connect(self.close)
        layout.addWidget(self.cancel_btn)

        self.setLayout(layout)

        self.positions = []  # store RAW LOGICAL positions; scaling handled later
        self.current_step = 0

        self.mouse_timer = QTimer()
        self.mouse_timer.timeout.connect(self.update_mouse_position)
        self.mouse_timer.start(100)

        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()

    def update_mouse_position(self):
        try:
            x, y = pyautogui.position()
            if x is None or y is None or str(x) == 'nan' or str(y) == 'nan':
                self.position_label.setText("Mouse position: (detecting...)")
                return
            self.position_label.setText(f"Mouse position: ({int(float(x))}, {int(float(y))})")
        except Exception as e:
            self.position_label.setText(f"Mouse: (error - {str(e)[:20]})")

    def capture_position(self):
        try:
            x, y = pyautogui.position()
            if x is None or y is None or str(x) == 'nan' or str(y) == 'nan':
                raise ValueError("Invalid mouse position")
            self.positions.append((int(float(x)), int(float(y))))

            if self.current_step == 0:
                self.current_step = 1
                self.instruction_label.setText("Step 2: Move to BOTTOM-RIGHT of last tile, press SPACE")
                self.capture_btn.setText("Or Click Here to Capture Final Position")
                self.shortcut_label.setText("Press SPACE to capture final position")
                self.shortcut_label.setStyleSheet(
                    "color: blue; padding:10px; background:#f0f0f0; border:2px solid blue; border-radius:6px;"
                )
            else:
                # Emit RAW logical points; GUI will scale + preview like main2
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


class WordleGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.solver = WordleSolver()
        self.processed_rows = set()

        # default to your known-good region (you can override via Set Grid Coordinates)
        self.solver.grid_region = {
            'left': 1120,
            'top': 588,
            'width': 660,
            'height': 798
        }

        self.coordinate_selector = None
        self.init_ui()

        # periodic updater
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_game_state)

    # ---- emoji legend ----
    @staticmethod
    def legend():
        # Wordle-style
        return {
            'green': '🟩',
            'yellow': '🟨',
            'gray': '⬛',
            'empty': '⬜'
        }

    def color_row_to_emoji(self, row_colors):
        lg = self.legend()
        return ' '.join(lg.get(c, '❓') for c in row_colors)

    def init_ui(self):
        self.setWindowTitle("Wordle Solver - Made by Ben :)")
        self.setGeometry(200, 200, 640, 540)

        layout = QVBoxLayout()

        # Title
        title = QLabel("Wordle Solver")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)

        # coords row
        coord_layout = QHBoxLayout()
        self.coord_btn = QPushButton("Set Grid Coordinates")
        self.coord_btn.clicked.connect(self.set_coordinates)
        self.preview_btn = QPushButton("Preview Grid (Red Box)")
        self.preview_btn.clicked.connect(self.save_grid_preview)
        self.coord_status = QLabel("Using default coordinates")
        coord_layout.addWidget(self.coord_btn)
        coord_layout.addWidget(self.preview_btn)
        coord_layout.addWidget(self.coord_status)
        layout.addLayout(coord_layout)

        # controls
        buttons = QHBoxLayout()
        self.analyze_btn = QPushButton("Analyze Current Game")
        self.start_monitoring_btn = QPushButton("Start Auto-Monitoring")
        self.stop_btn = QPushButton("Stop")
        self.clear_btn = QPushButton("Clear History")

        self.analyze_btn.clicked.connect(self.analyze_once)
        self.start_monitoring_btn.clicked.connect(self.start_monitoring)
        self.stop_btn.clicked.connect(self.stop_monitoring)
        self.clear_btn.clicked.connect(self.clear_history)
        self.stop_btn.setEnabled(False)

        buttons.addWidget(self.analyze_btn)
        buttons.addWidget(self.start_monitoring_btn)
        buttons.addWidget(self.stop_btn)
        buttons.addWidget(self.clear_btn)
        layout.addLayout(buttons)

        # status + suggestion
        self.status_label = QLabel("Ready. Click 'Analyze Current Game'.")
        layout.addWidget(self.status_label)

        self.next_word_label = QLabel("Next word: ---")
        self.next_word_label.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(self.next_word_label)

        # state + possible words
        game_state_layout = QHBoxLayout()

        state_layout = QVBoxLayout()
        state_layout.addWidget(QLabel("Current Game State:"))
        self.game_state_box = QTextEdit()
        self.game_state_box.setReadOnly(True)
        self.game_state_box.setMaximumHeight(160)
        state_layout.addWidget(self.game_state_box)

        words_layout = QVBoxLayout()
        words_layout.addWidget(QLabel("Possible Words:"))
        self.possible_words_box = QTextEdit()
        self.possible_words_box.setReadOnly(True)
        self.possible_words_box.setMaximumHeight(160)
        words_layout.addWidget(self.possible_words_box)

        game_state_layout.addLayout(state_layout)
        game_state_layout.addLayout(words_layout)
        layout.addLayout(game_state_layout)

        layout.addWidget(QLabel("Current Constraints:"))
        self.constraints_box = QTextEdit()
        self.constraints_box.setReadOnly(True)
        self.constraints_box.setMaximumHeight(120)
        layout.addWidget(self.constraints_box)

        self.setLayout(layout)

    # ---- coordinates ----
    def set_coordinates(self):
        try:
            pos = pyautogui.position()
            if pos is None or str(pos[0]) == 'nan' or str(pos[1]) == 'nan':
                raise ValueError("PyAutoGUI mouse detection not working")
            self.coordinate_selector = CoordinateSelector(self)
            self.coordinate_selector.coordinates_selected.connect(self.on_raw_points_selected)
            self.coordinate_selector.show()
            self.status_label.setText("Open: capture top-left, then bottom-right.")
        except Exception as e:
            QMessageBox.critical(
                self, "PyAutoGUI Error",
                f"Mouse detection failed: {e}\nCheck Accessibility permissions / display scaling."
            )

    def on_raw_points_selected(self, raw_points):
        """Receive RAW logical points, scale like main2, set grid, and save a red-border preview."""
        try:
            (x1_log, y1_log), (x2_log, y2_log) = raw_points

            # === SCALE EXACTLY LIKE main2 ===
            screen_size = pyautogui.size()  # logical size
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
                'left': left,
                'top': top,
                'width': right - left,
                'height': bottom - top
            }

            self.coord_status.setText(f"Coordinates: {left}, {top}  {right-left}x{bottom-top}")
            self.status_label.setText("Coordinates set successfully!")

            # Save red-border preview (full screen), just like main2
            
            #self._save_preview_image(img, left, top, right, bottom)

            # Quick sanity read (no UI change if it fails)
            game_state = self.solver.read_game_state(img, self.solver.grid_region)
            self.status_label.setText("Coordinates set, preview saved.")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to set coordinates:\n{str(e)}")
            self.status_label.setText("Failed to set coordinates")

    def _save_preview_image(self, bgr_fullscreen_img, left, top, right, bottom):
        """Draw the red rectangle and save a timestamped preview PNG."""
        # draw red border
        cv2.rectangle(bgr_fullscreen_img, (left, top), (right, bottom), (0, 0, 255), 3)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = f"grid_preview_gui_{ts}.png"
        cv2.imwrite(out_path, bgr_fullscreen_img)
        QMessageBox.information(
            self, "Preview Saved",
            f"Saved '{out_path}' with a red border.\nOpen it to verify alignment."
        )

    def save_grid_preview(self):
        """Manual button to re-save the red-border preview with current grid_region."""
        try:
            if not self.solver.grid_region:
                QMessageBox.warning(self, "No Coordinates", "Set grid coordinates first.")
                return
            screenshot = pyautogui.screenshot()
            img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            gr = self.solver.grid_region
            left, top = gr['left'], gr['top']
            right, bottom = gr['left'] + gr['width'], gr['top'] + gr['height']
            self._save_preview_image(img, left, top, right, bottom)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save preview:\n{e}")

    # ---- analysis / monitoring ----
    def analyze_once(self):

        try:
            self.status_label.setText("Analyzing...")
            QApplication.processEvents()

            screenshot = self.solver.take_screenshot()
            game_state = self.solver.read_game_state(screenshot, self.solver.grid_region)

            self.display_game_state(game_state)

            completed_rows = self.solver.get_completed_rows(game_state)
            if not completed_rows:
                self.status_label.setText("No completed rows yet. Play a word first!")
                self.next_word_label.setText("Next word: Try a strong starter")
                return

            # ONLY process rows we haven't seen before
            new_rows = [row for row in completed_rows if row not in self.processed_rows]

            if new_rows:
                self.prompt_for_words(new_rows, game_state)
                self.processed_rows.update(new_rows)

            # Always calculate suggestion with current constraints
            possible = self.solver.get_possible_words()
            if possible:
                suggestion = self.solver.suggest_best_word(possible)
                self.next_word_label.setText(f"Next word: {suggestion}")
                self.update_displays(game_state, possible)
                self.status_label.setText(f"Analysis complete. {len(possible)} possible words left.")
            else:
                self.next_word_label.setText("Next word: (none)")
                self.status_label.setText("No possible words found.")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Analysis failed:\n{str(e)}")
            self.status_label.setText("Analysis failed")

    def prompt_for_words(self, completed_rows, game_state):
        """Ask the word for each completed row (show emoji colors)."""
        from PyQt5.QtWidgets import QInputDialog
        for row_num in completed_rows:
            color_str = self.color_row_to_emoji(game_state[row_num])
            text, ok = QInputDialog.getText(
                self, f'Word for Row {row_num}',
                f'{color_str}\nWhat word did you play?'
            )
            word = (text or "").upper().strip()
            if ok and len(word) == 5:
                self.solver.update_constraints(word, game_state[row_num])

        possible = self.solver.get_possible_words()
        if possible:
            suggestion = self.solver.suggest_best_word(possible)
            self.next_word_label.setText(f"Next word: {suggestion}")
            self.update_displays(game_state, possible)
            self.status_label.setText(f"Analysis complete. {len(possible)} possible words left.")
        else:
            self.next_word_label.setText("Next word: (none)")
            self.status_label.setText("No possible words — check inputs/rows.")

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
                self.next_word_label.setText("🎉 WORDLE SOLVED!")
                self.stop_monitoring()
        except Exception as e:
            self.status_label.setText(f"Update failed: {str(e)}")

    # ---- UI helpers ----
    def display_game_state(self, game_state):
        """Display rows using EMOJIS."""
        text = ""
        for i, row in enumerate(game_state):
            row_str = self.color_row_to_emoji(row)
            text += f"Row {i}: {row_str}\n"
        self.game_state_box.setPlainText(text)

    def update_displays(self, game_state, possible_words):
        self.display_game_state(game_state)
        words_text = '\n'.join(possible_words[:50])
        if len(possible_words) > 50:
            words_text += f"\n... and {len(possible_words) - 50} more"
        self.possible_words_box.setPlainText(words_text)

        c = self.solver.current_constraints
        constraints_text = f"Green: {c['green']}\nYellow: {list(c['yellow'])}\nGray: {list(c['gray'])}"
        self.constraints_box.setPlainText(constraints_text)

    def clear_history(self):
        self.solver.current_constraints = {'green': {}, 'yellow': set(), 'gray': set(), 'yellow_positions': {}}
        self.processed_rows.clear() 
        self.next_word_label.setText("Next word: ---")
        self.game_state_box.clear()
        self.possible_words_box.clear()
        self.constraints_box.clear()
        self.status_label.setText("History cleared. Ready for new game.")


def main():
    app = QApplication(sys.argv)
    try:
        window = WordleGUI()
        window.show()
        sys.exit(app.exec_())
    except Exception as e:
        print(f"Failed to start GUI: {e}")
        print("Make sure PyQt5 is installed: pip install PyQt5")


if __name__ == "__main__":
    main()
