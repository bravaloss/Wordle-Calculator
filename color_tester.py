import pyautogui
import cv2
import numpy as np
from PIL import Image

def test_colors():
    """Test color detection on your specific Wordle setup"""
    
    # Take a screenshot
    print("Taking screenshot in 3 seconds...")
    print("Make sure Wordle is visible!")
    
    for i in range(3, 0, -1):
        print(f"{i}...")
        import time
        time.sleep(1)
    
    screenshot = pyautogui.screenshot()
    screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    
    # Your actual Wordle grid coordinates  
    grid_region = {
        'left': 1176,
        'top': 442,
        'width': 552,
        'height': 666
    }
    
    print(f"Using grid region: {grid_region}")
    print("(Update these coordinates using the coordinate finder!)")
    
    # Extract a sample tile to see what colors we're actually getting
    grid = screenshot_cv[grid_region['top']:grid_region['top']+grid_region['height'],
                        grid_region['left']:grid_region['left']+grid_region['width']]
    
    # Get the first tile (top-left)
    tile_height = grid_region['height'] // 6
    tile_width = grid_region['width'] // 5
    
    first_tile = grid[0:tile_height, 0:tile_width]
    
    # Get average color
    avg_color_bgr = np.mean(first_tile, axis=(0, 1))
    avg_color_rgb = (int(avg_color_bgr[2]), int(avg_color_bgr[1]), int(avg_color_bgr[0]))
    
    print(f"\nFirst tile average color (RGB): {avg_color_rgb}")
    
    # Show what we think each color should be
    expected_colors = {
        'green': (83, 141, 78),
        'yellow': (181, 159, 59), 
        'gray': (58, 58, 60),
        'empty': (211, 214, 218)
    }
    
    print("\nExpected colors:")
    for color_name, rgb in expected_colors.items():
        distance = np.sqrt(sum((avg_color_rgb[i] - rgb[i])**2 for i in range(3)))
        print(f"{color_name}: {rgb} (distance: {distance:.1f})")
    
    # Find closest match
    min_distance = float('inf')
    closest_color = 'unknown'
    
    for color_name, rgb in expected_colors.items():
        distance = np.sqrt(sum((avg_color_rgb[i] - rgb[i])**2 for i in range(3)))
        if distance < min_distance:
            min_distance = distance
            closest_color = color_name
    
    print(f"\nDetected as: {closest_color} (distance: {min_distance:.1f})")
    
    # Save the tile image so you can look at it
    cv2.imwrite('sample_tile.png', first_tile)
    print("Saved 'sample_tile.png' - check this image to see what we're analyzing")
    
    return avg_color_rgb

if __name__ == "__main__":
    test_colors()
