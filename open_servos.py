# Moves every servo to its OPEN position, one at a time, then holds.
# No camera or hand tracking needed.

import time
from pyfirmata2 import Arduino

PORT = 'COM3'
PAUSE = 1.0  # seconds between servos, so they don't all draw power at once

# (name, pin, open angle) - same angles as CameraModual.py
SERVOS = [
    ("Thumb",       8,  0),
    ("Pointer",     9,  0),
    ("Middle",      10, 0),
    ("Ring + pinky", 11, 0),  # one shared servo
    ("Thumb joint", 13, 180),  # must always stay between 90 and 180
    ("Wrist",       3,  0),
]

board = Arduino(PORT)

try:
    for name, pin, open_angle in SERVOS:
        print(f"{name} (pin {pin}) -> {open_angle} degrees")
        # servo_config turns the pin into a servo pin AND sends its first angle.
        # Using pin.mode = SERVO would send 0 first, which is unsafe for the thumb joint.
        board.servo_config(pin, angle=open_angle)
        time.sleep(PAUSE)

    print("\nAll servos were told to open.")
    input("They are holding now. Press Enter to release them and quit.")
finally:
    board.exit()  # releases the servos and the serial port
