
import pyautogui
import cv2
import numpy as np
import time

def find_coordinates():
    print("Coordinate Finder for Wordle Grid")
    print("=" * 40)
    print("1. Position mouse over TOP-LEFT of first tile and press Enter")
    print("2. Position mouse over BOTTOM-RIGHT of last tile and press Enter")

    time.sleep(1)
    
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

    # Detect scaling
    screen_size = pyautogui.size()
    screenshot = pyautogui.screenshot()
    img = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    real_h, real_w = img.shape[:2]

    scale_x = real_w / screen_size.width
    scale_y = real_h / screen_size.height

    left = int(positions[0][0] * scale_x)
    top = int(positions[0][1] * scale_y)
    right = int(positions[1][0] * scale_x)
    bottom = int(positions[1][1] * scale_y)

    coords = {
        'left': left,
        'top': top,
        'width': right - left,
        'height': bottom - top
    }
    
    print(f"\nCoordinates: {coords}")
    
    # Save to file for GUI to read
    with open('temp_coords.txt', 'w') as f:
        f.write(f"{left},{top},{right-left},{bottom-top}")
    
    return coords

if __name__ == "__main__":
    find_coordinates()
