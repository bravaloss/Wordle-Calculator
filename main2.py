import pyautogui
import cv2
import numpy as np
from PIL import Image
import pytesseract
import requests
from collections import Counter
import time
import threading
from pynput import keyboard

class WordleKeyLogger:
    def __init__(self):
        self.current_word = ""
        self.words_played = []
        self.listener = None
        self.monitoring = False

    def start_monitoring(self):
        """Start keyboard monitoring"""
        self.monitoring = True
        self.listener = keyboard.Listener(on_press=self.on_key_press)
        self.listener.start()

    def stop_monitoring(self):
        """Stop keyboard monitoring"""
        self.monitoring = False
        if self.listener:
            self.listener.stop()

    def on_key_press(self, key):
        """Handle key press events"""
        if not self.monitoring:
            return

        try:
            # Handle letter keys
            if hasattr(key, 'char') and key.char and key.char.isalpha():
                if len(self.current_word) < 5:
                    self.current_word += key.char.upper()

            # Handle backspace
            elif key == keyboard.Key.backspace:
                if self.current_word:
                    self.current_word = self.current_word[:-1]

            # Handle enter
            elif key == keyboard.Key.enter:
                if len(self.current_word) == 5:
                    self.words_played.append(self.current_word)
                    self.current_word = ""

        except AttributeError:
            # Special keys without char attribute
            pass

    def get_last_word(self):
        """Get the most recently played word"""
        return self.words_played[-1] if self.words_played else None

    def clear_words(self):
        """Clear all recorded words"""
        self.words_played = []
        self.current_word = ""

class WordleSolver:
    def __init__(self):
        # Load word list
        self.possible_words = self.load_word_list()
        self.current_constraints = {
            'green': {},  # position: letter
            'yellow': set(),  # letters that are in word but wrong position
            'gray': set(),  # letters not in word
            'yellow_positions': {}  # letter: set of positions it can't be in
        }

        # Wordle color definitions (RGB values) - FINAL CALIBRATED COLORS
        self.colors = {
            'green': (95, 129, 86),    # Correct position - AVERAGED FROM ALL GREEN TILES
            'yellow': (155, 142, 76),  # Wrong position - AVERAGED FROM ALL YELLOW TILES
            'gray': (61, 62, 63),      # Not in word - AVERAGED FROM ALL GRAY TILES
            'empty': (21, 21, 22)      # Empty tile
        }

        # Grid region will be set by coordinate finder
        self.grid_region = None

        # Keyboard logger
        self.key_logger = WordleKeyLogger()

    def load_word_list(self):

        """Load 5-letter words from Tab Atkins' word list."""
        try:

            url = "https://raw.githubusercontent.com/tabatkins/wordle-list/main/words"
            resp = requests.get(url, timeout=8)
            resp.raise_for_status()
            # The file is whitespace-separated; split() handles spaces/newlines/tabs.
            words = [w.upper() for w in resp.text.split() if len(w) == 5 and w.isalpha()]
            # Dedupe just in case
            return sorted(set(words))
        except Exception:

            # Fallback to your existing tiny list if network fails
            return ['SLATE', 'AROSE', 'AUDIO', 'ADIEU', 'HOUSE', 'MONEY', 'LIGHT', 'WORLD', 'GREAT']

    def find_coordinates(self):
        """Interactive coordinate finder with scaling detection"""
        print("Coordinate Finder for Wordle Grid")
        print("=" * 40)
        print("Instructions:")
        print("1. Open Wordle in your browser.")
        print("2. Position your mouse over the TOP-LEFT of the first tile and press Enter.")
        print("3. Position your mouse over the BOTTOM-RIGHT of the last tile and press Enter.")
        print("Preview will be saved as grid_preview.png.")

        time.sleep(2)

        positions = []
        for i in range(2):
            if i == 0:
                print("Move mouse to TOP-LEFT of first tile, press Enter")
            else:
                print("Move mouse to BOTTOM-RIGHT of last tile, press Enter")
            input("Press Enter when ready...")
            x, y = pyautogui.position()
            positions.append((x, y))
            print(f"Captured: {x}, {y}")

        # Detect scaling factor
        screen_size = pyautogui.size()  # logical size
        screenshot = pyautogui.screenshot()
        img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        real_h, real_w = img.shape[:2]

        scale_x = real_w / screen_size.width
        scale_y = real_h / screen_size.height
        print(f"Detected scale factors: x={scale_x:.2f}, y={scale_y:.2f}")

        # Apply scaling
        left = int(positions[0][0] * scale_x)
        top = int(positions[0][1] * scale_y)
        right = int(positions[1][0] * scale_x)
        bottom = int(positions[1][1] * scale_y)

        width = right - left
        height = bottom - top

        self.grid_region = {
            'left': left,
            'top': top,
            'width': width,
            'height': height
        }

        print(f"Coordinates (scaled): {self.grid_region}")

        # Draw rectangle and save preview
        cv2.rectangle(img, (left, top), (right, bottom), (0, 0, 255), 3)
        cv2.imwrite("grid_preview.png", img)
        print("Saved 'grid_preview.png' – check alignment.")

        return self.grid_region

    def take_screenshot(self, region=None):
        """Take a screenshot of the screen or specific region"""
        screenshot = pyautogui.screenshot(region=region)
        return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

    def find_wordle_grid(self, screenshot):
        """Return the grid region (set by coordinate finder)"""
        # Force use your working coordinates for now
        working_coordinates = {
            'left': 1120,
            'top': 588,
            'width': 660,
            'height': 798
        }
        return working_coordinates

    def detect_tile_color(self, tile_image):
        """Detect the color of a single tile"""
        # Get the average color of the tile
        avg_color = np.mean(tile_image, axis=(0, 1))

        # Convert BGR to RGB for comparison
        avg_color_rgb = (int(avg_color[2]), int(avg_color[1]), int(avg_color[0]))

        # Find the closest match to our known colors
        min_distance = float('inf')
        detected_color = 'empty'

        for color_name, color_rgb in self.colors.items():
            # Calculate Euclidean distance in RGB space
            distance = np.sqrt(sum((avg_color_rgb[i] - color_rgb[i])**2 for i in range(3)))
            if distance < min_distance:
                min_distance = distance
                detected_color = color_name

        return detected_color

    def read_game_state(self, screenshot, grid_region):
        """Read the current state of the Wordle game"""
        # Extract grid from screenshot
        grid = screenshot[grid_region['top']:grid_region['top']+grid_region['height'],
                         grid_region['left']:grid_region['left']+grid_region['width']]

        # Divide into 6 rows and 5 columns
        rows, cols = 6, 5
        tile_height = grid_region['height'] // rows
        tile_width = grid_region['width'] // cols

        game_state = []

        for row in range(rows):
            row_state = []
            for col in range(cols):
                # Extract individual tile
                y1 = row * tile_height
                y2 = (row + 1) * tile_height
                x1 = col * tile_width
                x2 = (col + 1) * tile_width

                tile = grid[y1:y2, x1:x2]
                color = self.detect_tile_color(tile)
                row_state.append(color)

            game_state.append(row_state)

        return game_state

    def read_row_word(self, screenshot, grid_region, row_num):
        """Read the 5-letter word from a completed row using OCR."""
        grid = screenshot[grid_region['top']:grid_region['top']+grid_region['height'],
                         grid_region['left']:grid_region['left']+grid_region['width']]

        rows, cols = 6, 5
        tile_height = grid_region['height'] // rows
        tile_width = grid_region['width'] // cols

        word = ""
        for col in range(cols):
            y1 = row_num * tile_height
            y2 = (row_num + 1) * tile_height
            x1 = col * tile_width
            x2 = (col + 1) * tile_width

            tile = grid[y1:y2, x1:x2]

            # Crop a small border to remove tile edges
            margin = max(4, tile.shape[0] // 8)
            tile = tile[margin:-margin, margin:-margin]

            # Convert to grayscale and threshold — letter is bright on dark/colored bg
            gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY)

            # Scale up for better OCR accuracy
            scale = 4
            big = cv2.resize(thresh, (thresh.shape[1] * scale, thresh.shape[0] * scale),
                             interpolation=cv2.INTER_NEAREST)

            pil_img = Image.fromarray(big)
            config = "--psm 10 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            char = pytesseract.image_to_string(pil_img, config=config).strip().upper()
            word += char[0] if char else "?"

        return word if len(word) == 5 and "?" not in word else None

    def update_constraints(self, word, colors):
        """Update word constraints based on feedback - simplified fix"""
        word = word.upper()

        # Track which letters appear and their results
        letter_results = {}
        for i, (letter, color) in enumerate(zip(word, colors)):
            if letter not in letter_results:
                letter_results[letter] = []
            letter_results[letter].append((i, color))

        # Process each letter's results
        for letter, results in letter_results.items():
            has_green = any(color == 'green' for pos, color in results)
            has_yellow = any(color == 'yellow' for pos, color in results)

            # Process each position
            for pos, color in results:
                if color == 'green':
                    self.current_constraints['green'][pos] = letter
                elif color == 'yellow':
                    self.current_constraints['yellow'].add(letter)
                    if letter not in self.current_constraints['yellow_positions']:
                        self.current_constraints['yellow_positions'][letter] = set()
                    self.current_constraints['yellow_positions'][letter].add(pos)

            # Only mark as gray if letter has NO green or yellow instances
            if not has_green and not has_yellow:
                self.current_constraints['gray'].add(letter)



    def is_word_valid(self, word):
        """Check if a word satisfies all current constraints"""
        word = word.upper()

        # Check gray letters (not in word)
        if any(letter in word for letter in self.current_constraints['gray']):
            return False

        # Check green letters (correct position)
        for pos, letter in self.current_constraints['green'].items():
            if word[pos] != letter:
                return False

        # Check yellow letters (in word but wrong position)
        for letter in self.current_constraints['yellow']:
            if letter not in word:
                return False

            # Check that yellow letters aren't in their known wrong positions
            if letter in self.current_constraints['yellow_positions']:
                wrong_positions = self.current_constraints['yellow_positions'][letter]
                for pos in wrong_positions:
                    if word[pos] == letter:
                        return False

        return True

    def get_possible_words(self):
        """Get all words that satisfy current constraints"""
        return [word for word in self.possible_words if self.is_word_valid(word)]

    def calculate_letter_frequencies(self, words):
        """Calculate letter frequency for remaining possible words"""
        freq = Counter()
        for word in words:
            for letter in set(word):  # Count each letter once per word
                freq[letter] += 1
        return freq

    def suggest_best_word(self, possible_words=None):

        """Suggest a random word from possible words"""

        if possible_words is None:
            possible_words = self.get_possible_words()

        if not possible_words:
            return None

        # Just pick a random word from all possibilities
        import random
        return random.choice(possible_words)

    def check_if_won(self, game_state):
        """Check if the game has been won (any row is all green)"""
        for row in game_state:
            if all(color == 'green' for color in row):
                return True
        return False

    def get_completed_rows(self, game_state):
        """Get all completed rows that we haven't processed yet"""
        completed_rows = []
        for i, row in enumerate(game_state):
            if all(color != 'empty' for color in row):
                completed_rows.append(i)
        return completed_rows

    def solve_step(self):
        """Execute one step of the solving process"""
        print("\n" + "="*50)
        print("Taking screenshot...")
        screenshot = self.take_screenshot()

        print("Finding Wordle grid...")
        grid_region = self.find_wordle_grid(screenshot)

        print("Reading game state...")
        game_state = self.read_game_state(screenshot, grid_region)

        # Check if won
        if self.check_if_won(game_state):
            print("WORDLE SOLVED! Congratulations!")
            return "WON"

        # Find completed rows
        completed_rows = self.get_completed_rows(game_state)

        if not completed_rows:
            print("No completed rows found. Play the suggested word first!")
        else:
            print(f"Found {len(completed_rows)} completed row(s)")

            # Process each completed row with keyboard data
            for row_num in completed_rows:
                print(f"\nProcessing row {row_num}: {game_state[row_num]}")

                # Try to get word from keyboard logger
                if len(self.key_logger.words_played) > row_num:
                    word = self.key_logger.words_played[row_num]
                    print(f"Auto-detected word: {word}")
                else:
                    # Fallback to manual input
                    word = input(f"What word did you play in row {row_num}? ").upper().strip()

                if len(word) == 5:
                    print(f"Updating constraints with '{word}' and colors {game_state[row_num]}")
                    self.update_constraints(word, game_state[row_num])
                else:
                    print("Invalid word length! Skipping this row.")

        # Calculate and suggest next word
        print("\nCalculating possible words...")
        possible_words = self.get_possible_words()
        print(f"Possible words remaining: {len(possible_words)}")

        if len(possible_words) <= 10:
            print(f"Remaining words: {possible_words}")

        if possible_words:
            suggested_word = self.suggest_best_word(possible_words)
            print(f"\nNEXT WORD TO PLAY: {suggested_word}")
            return suggested_word
        else:
            print("No possible words found! Something went wrong.")
            return None

    def solve_continuously(self):
        """Keep solving until the Wordle is complete"""
        print("Starting continuous Wordle solver with keyboard monitoring!")
        print("Make sure Wordle is visible on your screen.")
        print("I'll monitor your typing and suggest words until you win!")

        # Start keyboard monitoring
        self.key_logger.start_monitoring()

        attempts = 0
        max_attempts = 6

        try:
            while attempts < max_attempts:
                print(f"\n{'='*20} ATTEMPT {attempts + 1} {'='*20}")

                result = self.solve_step()

                if result == "WON":
                    print(f"Solved in {attempts + 1} attempts!")
                    break
                elif result is None:
                    print("Error occurred. Stopping.")
                    break
                else:
                    print(f"\nPlay '{result}' in Wordle, then press Enter to continue...")
                    input("Press Enter after you've played the word...")
                    attempts += 1

            if attempts >= max_attempts:
                print("Reached maximum attempts. Better luck next time!")

            print("\nGame session complete!")

        finally:
            # Always stop keyboard monitoring
            self.key_logger.stop_monitoring()

# Example usage
def main():
    solver = WordleSolver()

    print("Wordle Solver with Keyboard Monitoring")
    print("=" * 45)

    # Ask if user wants to detect coordinates or use defaults
    print("Choose coordinate setup:")
    print("1. Auto-detect coordinates (position mouse on grid)")
    print("2. Use last working coordinates (1120, 588, 660, 798)")

    coord_choice = input("Enter choice (1 or 2): ").strip()

    if coord_choice == "1":
        # Step 1: Find coordinates
        print("\nSTEP 1: Setting up grid coordinates")
        solver.find_coordinates()

        # Step 2: Confirm coordinates
        print(f"\nSTEP 2: Coordinate confirmation")
        print("Check 'grid_preview.png' to verify the red box covers your Wordle grid exactly.")
        confirm = input("Does the preview look correct? (y/n): ").lower().strip()

        if confirm != 'y':
            print("Please restart and reposition the coordinates.")
            return
    else:
        # Use working coordinates
        solver.grid_region = {
            'left': 1120,
            'top': 588,
            'width': 660,
            'height': 798
        }
        print(f"Using saved coordinates: {solver.grid_region}")

    # Step 3: Choose mode and solve
    print(f"\nChoose solving mode")
    print("This will help you solve Wordle step by step!")
    print("Make sure Wordle is visible on your screen.")

    print("\nChoose mode:")
    print("1. Single step (analyze current state once)")
    print("2. Continuous solving with keyboard monitoring")

    choice = input("Enter choice (1 or 2): ").strip()

    if choice == "2":
        solver.solve_continuously()
    else:
        print("\nSingle step mode...")
        time.sleep(2)
        try:
            suggested_word = solver.solve_step()
            if suggested_word and suggested_word != "WON":
                print(f"\nPlay this word: {suggested_word}")
        except Exception as e:
            print(f"Error: {e}")
            print("You may need to adjust the grid coordinates or install required packages")

if __name__ == "__main__":
    main()
