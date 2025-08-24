import pyautogui
import cv2
import numpy as np
import time

def calibrate_colors():
    """Quick calibration for your Wordle colors"""
    
    # Your detected coordinates
    grid_region = {
        'left': 1126,
        'top': 590,
        'width': 652,
        'height': 792
    }
    
    print("Quick Color Calibrator")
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
    
    print("Analyzing all rows...")
    
    all_colors = {}
    
    # Check all rows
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
            row_colors.append(avg_color_rgb)
        
        # Check if this row is not all empty
        is_empty = all(sum(color) < 100 for color in row_colors)
        
        if not is_empty:
            print(f"\nFound completed row {row}:")
            
            if row == 0:  # PENIS row
                words = "PENIS"
                expected = ["gray", "yellow", "gray", "gray", "gray"]
                for col, color in enumerate(row_colors):
                    print(f"  {words[col]}: RGB{color} -> {expected[col]}")
                    all_colors[expected[col]] = color
                    
            elif row == 2:  # TIGER row (assuming it's row 2, adjust if different)
                words = "TIGER"
                expected = ["gray", "gray", "green", "green", "gray"]  # T=gray, I=gray, G=green, E=green, R=gray
                for col, color in enumerate(row_colors):
                    print(f"  {words[col]}: RGB{color} -> {expected[col]}")
                    if expected[col] not in all_colors:
                        all_colors[expected[col]] = color
            else:
                # Just show what we see
                for col, color in enumerate(row_colors):
                    print(f"  Col {col}: RGB{color}")
    
    # Get empty color
    empty_row = 5  # Last row should be empty
    empty_tile = grid[empty_row*tile_height:(empty_row+1)*tile_height, 0:tile_width]
    avg_color_bgr = np.mean(empty_tile, axis=(0, 1))
    all_colors['empty'] = (int(avg_color_bgr[2]), int(avg_color_bgr[1]), int(avg_color_bgr[0]))
    
    print(f"\n" + "="*40)
    print("FINAL CALIBRATED COLORS:")
    for color_name in ['gray', 'yellow', 'green', 'empty']:
        if color_name in all_colors:
            print(f"{color_name.upper():8}: {all_colors[color_name]}")
    
    return all_colors

if __name__ == "__main__":
    calibrate_colors()
