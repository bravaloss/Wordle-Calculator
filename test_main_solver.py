import pyautogui
import cv2
import numpy as np
import time

# Copy the exact classes from main solver
class WordleSolver:
    def __init__(self):
        self.colors = {
            'green': (95, 129, 86),
            'yellow': (155, 142, 76),
            'gray': (61, 62, 63),
            'empty': (21, 21, 22)
        }
        self.grid_region = {
            'left': 1126,
            'top': 590,
            'width': 652,
            'height': 792
        }
        
    def take_screenshot(self, region=None):
        screenshot = pyautogui.screenshot(region=region)
        return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    
    def detect_tile_color(self, tile_image):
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

def test_main_solver():
    print("Testing Main Solver Detection")
    print("=" * 30)
    
    solver = WordleSolver()
    
    print("Taking screenshot...")
    screenshot = solver.take_screenshot()
    
    print("Reading game state...")
    game_state = solver.read_game_state(screenshot, solver.grid_region)
    
    print("\nGame state detected by main solver:")
    for i, row in enumerate(game_state):
        print(f"Row {i}: {row}")
    
    print(f"\nSpecifically row 1: {game_state[1]}")
    print("Expected: ['yellow', 'gray', 'gray', 'yellow', 'gray'] (UNION)")

if __name__ == "__main__":
    test_main_solver()
