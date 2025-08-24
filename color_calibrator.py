import pyautogui
import cv2
import numpy as np
import time

def calibrate_colors():
    """Find the actual RGB values for your Wordle colors"""
    
    grid_region = {
        'left': 1176,
        'top': 442,
        'width': 552,
        'height': 666
    }
    
    print("Color Calibrator - Finding your actual Wordle colors")
    print("=" * 50)
    print("Taking screenshot...")
    
    # Take screenshot
    screenshot = pyautogui.screenshot()
    screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    
    # Extract the grid
    grid = screenshot_cv[grid_region['top']:grid_region['top']+grid_region['height'],
                        grid_region['left']:grid_region['left']+grid_region['width']]
    
    # Calculate tile dimensions
    tile_height = grid_region['height'] // 6
    tile_width = grid_region['width'] // 5
    
    # Get colors from specific tiles we know
    sample_colors = {}
    
    # Row 0: has green, green, gray, gray, gray
    # Get green color from row 0, col 0
    tile = grid[0:tile_height, 0:tile_width]
    avg_color_bgr = np.mean(tile, axis=(0, 1))
    sample_colors['green'] = (int(avg_color_bgr[2]), int(avg_color_bgr[1]), int(avg_color_bgr[0]))
    
    # Get gray color from row 0, col 2  
    tile = grid[0:tile_height, 2*tile_width:3*tile_width]
    avg_color_bgr = np.mean(tile, axis=(0, 1))
    sample_colors['gray'] = (int(avg_color_bgr[2]), int(avg_color_bgr[1]), int(avg_color_bgr[0]))
    
    # Get empty color from row 1, col 0 (should be empty)
    tile = grid[tile_height:2*tile_height, 0:tile_width]
    avg_color_bgr = np.mean(tile, axis=(0, 1))
    sample_colors['empty'] = (int(avg_color_bgr[2]), int(avg_color_bgr[1]), int(avg_color_bgr[0]))
    
    print("Detected colors from your Wordle:")
    print(f"Green:  {sample_colors['green']}")
    print(f"Gray:   {sample_colors['gray']}")  
    print(f"Empty:  {sample_colors['empty']}")
    
    print("\nOriginal expected colors:")
    original_colors = {
        'green': (83, 141, 78),
        'yellow': (181, 159, 59),
        'gray': (58, 58, 60),
        'empty': (211, 214, 218)
    }
    
    for name, color in original_colors.items():
        print(f"{name.capitalize()}: {color}")
    
    # Calculate distances to see how far off we are
    print("\nDistance from expected:")
    for name in ['green', 'gray', 'empty']:
        if name in sample_colors:
            distance = np.sqrt(sum((sample_colors[name][i] - original_colors[name][i])**2 for i in range(3)))
            print(f"{name}: {distance:.1f}")
    
    return sample_colors

def test_with_new_colors(sample_colors):
    """Test the detection with the new color values"""
    
    grid_region = {
        'left': 1176,
        'top': 442,
        'width': 552,
        'height': 666
    }
    
    # Take screenshot
    screenshot = pyautogui.screenshot()
    screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    
    # Extract the grid
    grid = screenshot_cv[grid_region['top']:grid_region['top']+grid_region['height'],
                        grid_region['left']:grid_region['left']+grid_region['width']]
    
    # Use the detected colors plus yellow (we'll keep the original yellow for now)
    colors = {
        'green': sample_colors['green'],
        'yellow': (181, 159, 59),  # Keep original
        'gray': sample_colors['gray'],
        'empty': sample_colors['empty']
    }
    
    print(f"\nTesting with updated colors: {colors}")
    
    tile_height = grid_region['height'] // 6
    tile_width = grid_region['width'] // 5
    
    print("\nRe-checking all rows:")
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
    sample_colors = calibrate_colors()
    test_with_new_colors(sample_colors)
