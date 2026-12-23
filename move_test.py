# Moves one servo back and forth so you can see if it works.
# TAKE THE THREAD OFF THE HORN FIRST.

import time
from pyfirmata2 import Arduino

PORT = 'COM3'
PIN = 11  # ring + pinky (one shared servo)
# Other servos: thumb 8, pointer 9, middle 10, thumb joint 13, wrist 3

if PIN == 13:
    ANGLES = [180, 135, 90, 135, 180]  # thumb joint must stay between 90 and 180
else:
    ANGLES = [0, 45, 90, 45, 0]        # starts and ends at open

board = Arduino(PORT)

try:
    board.servo_config(PIN, angle=ANGLES[0])
    print(f"Start: {ANGLES[0]} degrees")
    time.sleep(2)

    for angle in ANGLES[1:]:
        print(f"Moving to {angle} degrees")
        board.digital[PIN].write(angle)
        time.sleep(2)

    print(f"\nDone. It should be back at open ({ANGLES[-1]} degrees).")
    input("Press Enter to stop the signal, then unplug the USB.")
finally:
    board.exit()
