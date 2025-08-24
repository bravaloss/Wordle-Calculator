import pyautogui
import cv2
import numpy as np
from PIL import Image
import time

def debug_wordle():
    """Debug what the solver is actually seeing"""
    
    # Your coordinates
    grid_region = {
        'left': 1176,
        'top': 442,
        'width': 552,
        'height': 666
    }
    
    print("Debug Wordle Detection")
    print("=" * 30)
    print(f"Grid region: {grid_region}")
    print("\nTaking screenshot in 3 seconds...")
    print("Make sure Wordle is visible!")
    
    for i in range(3, 0, -1):
        print(f"{i}...")
        time.sleep(1)
    
    # Take screenshot
    screenshot = pyautogui.screenshot()
    screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    
    # Extract the grid
    grid = screenshot_cv[grid_region['top']:grid_region['top']+grid_region['height'],
                        grid_region['left']:grid_region['left']+grid_region['width']]
    
    # Save the full grid so you can see it
    cv2.imwrite('full_grid.png', grid)
    print("Saved 'full_grid.png' - this shows the entire captured area")
    
    # Calculate tile dimensions
    rows, cols = 6, 5
    tile_height = grid_region['height'] // rows
    tile_width = grid_region['width'] // cols
    
    print(f"\nGrid dimensions: {grid_region['width']} x {grid_region['height']}")
    print(f"Tile dimensions: {tile_width} x {tile_height}")
    
    # Wordle color definitions
    colors = {
        'green': (83, 141, 78),
        'yellow': (181, 159, 59),
        'gray': (58, 58, 60),
        'empty': (211, 214, 218)
    }
    
    # Check each tile in the first row
    print("\nAnalyzing first row:")
    for col in range(5):
        # Extract tile
        x1 = col * tile_width
        x2 = (col + 1) * tile_width
        y1 = 0
        y2 = tile_height
        
        tile = grid[y1:y2, x1:x2]
        
        # Save individual tile
        cv2.imwrite(f'tile_{col}.png', tile)
        
        # Get average color (convert BGR to RGB)
        avg_color_bgr = np.mean(tile, axis=(0, 1))
        avg_color_rgb = (int(avg_color_bgr[2]), int(avg_color_bgr[1]), int(avg_color_bgr[0]))
        
        # Find closest color
        min_distance = float('inf')
        detected_color = 'unknown'
        
        for color_name, color_rgb in colors.items():
            distance = np.sqrt(sum((avg_color_rgb[i] - color_rgb[i])**2 for i in range(3)))
            if distance < min_distance:
                min_distance = distance
                detected_color = color_name
        
        print(f"Tile {col}: RGB{avg_color_rgb} -> {detected_color} (distance: {min_distance:.1f})")
    
    print(f"\nSaved images:")
    print("- full_grid.png (entire captured area)")
    print("- tile_0.png through tile_4.png (individual tiles)")
    print("\nCheck these images to see if the capture looks right!")
    
    # Also check if there are any completed rows
    print("\nChecking all rows for completion:")
    for row in range(6):
        row_colors = []
        for col in range(5):
            x1 = col * tile_width
            x2 = (col + 1) * tile_width
            y1 = row * tile_height
            y2 = (row + 1) * tile_height
            
            tile = grid[y1:y2, x1:x2]
            avg_color_bgr = np.mean(tile, axis=(0, 1))
            avg_color_rgb = (int(avg_color_bgr[2]), int(avg_color_bgr[1]), int(avg_color_bgr[0]))
            
            # Find closest color
            min_distance = float('inf')
            detected_color = 'empty'
            
            for color_name, color_rgb in colors.items():
                distance = np.sqrt(sum((avg_color_rgb[i] - color_rgb[i])**2 for i in range(3)))
                if distance < min_distance:
                    min_distance = distance
                    detected_color = color_name
            
            row_colors.append(detected_color)
        
        is_completed = all(color != 'empty' for color in row_colors)
        print(f"Row {row}: {row_colors} {'(COMPLETED)' if is_completed else ''}")

if __name__ == "__main__":
    debug_wordle()
