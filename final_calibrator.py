import pyautogui
import cv2
import numpy as np
import time

def final_calibration():
    """Get ALL the colors from your current Wordle"""
    
    # Your detected coordinates
    grid_region = {
        'left': 1126,
        'top': 590,
        'width': 652,
        'height': 792
    }
    
    print("Final Color Calibrator")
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
    
    print("Analyzing your current Wordle state:")
    print("Row 0: PENIS - P=gray, E=yellow, N=gray, I=gray, S=gray")
    print("Row 1: UNION - U=yellow, N=gray, I=gray, O=yellow, N=gray") 
    print("Row 2: TIGER - T=yellow, I=gray, G=gray, E=green, R=green")
    
    all_samples = {
        'gray': [],
        'yellow': [],
        'green': []
    }
    
    # Row 0: PENIS
    row = 0
    expected_0 = ['gray', 'yellow', 'gray', 'gray', 'gray']
    for col in range(5):
        x1, x2 = col * tile_width, (col + 1) * tile_width
        y1, y2 = row * tile_height, (row + 1) * tile_height
        tile = grid[y1:y2, x1:x2]
        avg_color = np.mean(tile, axis=(0, 1))
        color_rgb = (int(avg_color[2]), int(avg_color[1]), int(avg_color[0]))
        all_samples[expected_0[col]].append(color_rgb)
        print(f"PENIS[{col}]: {color_rgb} -> {expected_0[col]}")
    
    # Row 1: UNION  
    row = 1
    expected_1 = ['yellow', 'gray', 'gray', 'yellow', 'gray']
    for col in range(5):
        x1, x2 = col * tile_width, (col + 1) * tile_width
        y1, y2 = row * tile_height, (row + 1) * tile_height
        tile = grid[y1:y2, x1:x2]
        avg_color = np.mean(tile, axis=(0, 1))
        color_rgb = (int(avg_color[2]), int(avg_color[1]), int(avg_color[0]))
        all_samples[expected_1[col]].append(color_rgb)
        print(f"UNION[{col}]: {color_rgb} -> {expected_1[col]}")
    
    # Row 2: TIGER
    row = 2  
    expected_2 = ['yellow', 'gray', 'gray', 'green', 'green']
    for col in range(5):
        x1, x2 = col * tile_width, (col + 1) * tile_width
        y1, y2 = row * tile_height, (row + 1) * tile_height
        tile = grid[y1:y2, x1:x2]
        avg_color = np.mean(tile, axis=(0, 1))
        color_rgb = (int(avg_color[2]), int(avg_color[1]), int(avg_color[0]))
        all_samples[expected_2[col]].append(color_rgb)
        print(f"TIGER[{col}]: {color_rgb} -> {expected_2[col]}")
    
    # Get empty color
    empty_tile = grid[5*tile_height:6*tile_height, 0:tile_width]
    avg_color = np.mean(empty_tile, axis=(0, 1))
    empty_color = (int(avg_color[2]), int(avg_color[1]), int(avg_color[0]))
    
    # Calculate average colors
    final_colors = {}
    for color_type, samples in all_samples.items():
        if samples:
            avg_r = sum(s[0] for s in samples) // len(samples)
            avg_g = sum(s[1] for s in samples) // len(samples)  
            avg_b = sum(s[2] for s in samples) // len(samples)
            final_colors[color_type] = (avg_r, avg_g, avg_b)
    
    final_colors['empty'] = empty_color
    
    print(f"\n" + "="*50)
    print("FINAL AVERAGED COLORS:")
    for color_name, color_val in final_colors.items():
        print(f"{color_name.upper():8}: {color_val}")
    
    return final_colors

if __name__ == "__main__":
    final_calibration()
