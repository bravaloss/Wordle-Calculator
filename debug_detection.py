import pyautogui
import cv2
import numpy as np
import time

def debug_detection():
    """Debug exactly what the solver is seeing"""
    
    # Your coordinates
    grid_region = {
        'left': 1126,
        'top': 590,
        'width': 652,
        'height': 792
    }
    
    # Your calibrated colors
    colors = {
        'green': (95, 129, 86),
        'yellow': (155, 142, 76),
        'gray': (61, 62, 63),
        'empty': (21, 21, 22)
    }
    
    print("Debug Color Detection")
    print("=" * 30)
    print("Taking screenshot in 2 seconds...")
    time.sleep(2)
    
    # Take screenshot
    screenshot = pyautogui.screenshot()
    screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    
    # Extract the grid
    grid = screenshot_cv[grid_region['top']:grid_region['top']+grid_region['height'],
                        grid_region['left']:grid_region['left']+grid_region['width']]
    
    # Calculate tile dimensions
    tile_height = grid_region['height'] // 6
    tile_width = grid_region['width'] // 5
    
    print(f"Grid dimensions: {grid_region['width']} x {grid_region['height']}")
    print(f"Tile dimensions: {tile_width} x {tile_height}")
    
    # Test row 1 (UNION) specifically
    row = 1
    print(f"\nTesting row {row} (should be UNION):")
    
    for col in range(5):
        # Extract tile exactly like the solver does
        y1 = row * tile_height
        y2 = (row + 1) * tile_height
        x1 = col * tile_width
        x2 = (col + 1) * tile_width
        
        tile = grid[y1:y2, x1:x2]
        
        # Get average color exactly like the solver does
        avg_color = np.mean(tile, axis=(0, 1))
        
        # Find closest match exactly like the solver does
        min_distance = float('inf')
        detected_color = 'empty'
        
        for color_name, color_rgb in colors.items():
            # Calculate distance exactly like the solver (note the BGR to RGB conversion)
            distance = np.sqrt(sum((avg_color[i] - color_rgb[2-i])**2 for i in range(3)))
            if distance < min_distance:
                min_distance = distance
                detected_color = color_name
        
        # Convert BGR to RGB for display
        avg_color_rgb = (int(avg_color[2]), int(avg_color[1]), int(avg_color[0]))
        
        expected_letter = "UNION"[col]
        expected_color = ['yellow', 'gray', 'gray', 'yellow', 'gray'][col]
        
        print(f"  Col {col} ({expected_letter}): RGB{avg_color_rgb} -> detected as '{detected_color}' (expected '{expected_color}') distance: {min_distance:.1f}")
        
        # Show distances to all colors
        print(f"    Distances: ", end="")
        for color_name, color_rgb in colors.items():
            distance = np.sqrt(sum((avg_color_rgb[i] - color_rgb[i])**2 for i in range(3)))
            print(f"{color_name}:{distance:.1f} ", end="")
        print()

if __name__ == "__main__":
    debug_detection()
