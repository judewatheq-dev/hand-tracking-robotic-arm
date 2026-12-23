import os
os.environ["OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS"] = "0"
import cv2 as cv
import numpy as np
import time
import mediapipe as mp
from pyfirmata2 import Arduino, SERVO
import math

#Define arduino
board = Arduino('COM3')

#Define each finger (board.digital is a list, so use square brackets)
thumbPin = board.digital[8]
pointerPin = board.digital[9]
middlePin = board.digital[10]
ringPin = board.digital[11]
pinkyPin = board.digital[12]
thumbJoint = board.digital[13]

rotationPin = board.digital[3]

#set pins to servo
thumbPin.mode = SERVO
pointerPin.mode = SERVO
middlePin.mode = SERVO
ringPin.mode = SERVO
pinkyPin.mode = SERVO
board.servo_config(13, angle=180)  # sets servo mode AND starts at 180 (mode = SERVO would send 0 first)
rotationPin.mode = SERVO

#servo should be set at zero
thumbPin.write(0)
pointerPin.write(0)
middlePin.write(0)
ringPin.write(0)
pinkyPin.write(0)

#Thumb joint servo should never be out of the interval 180-90 degrees !!!
thumbJoint.write(180)
rotationPin.write(0)

# FIX: removed the extra camera (cam = cv.VideoCapture(0)), the global
# mpHands/hands/mpDraw and the global tipIds/dipIds/pipIds.
# The HandDetector class already has its own copies of all of these.

#servo functions
def moveServoAngle(angle, pin):
    if angle > 160:
        pin.write(0) #if its staight then it will make it fully straight
    elif angle <= 160: #if bent even slighlty will bentd it fully   (there are no in betweens!!)
        pin.write(180)

# FIX: renamed isUp -> isCurled, because fingersUp() returns 1 when a finger is DOWN (curled)
def moveServoBool(isCurled, pin):
    if isCurled:
        pin.write(180)  # curl the finger
    else:
        pin.write(0)    # straighten the finger

class HandDetector:
    def __init__(self, mode=False, maxHands=2, detectionCon=0.5, trackCon=0.5):
        self.mode = mode
        self.maxHands = maxHands
        self.detectionCon = detectionCon
        self.trackCon = trackCon

        self.mpHands = mp.solutions.hands
        self.hands = self.mpHands.Hands(static_image_mode=self.mode, max_num_hands=self.maxHands,min_detection_confidence=self.detectionCon,
            min_tracking_confidence=self.trackCon)
        self.mpDraw = mp.solutions.drawing_utils

        self.tipIds = [4, 8, 12, 16, 20] #for tips of fingers
        self.dipIds = [3, 7, 11, 15, 19] #for joint below tip
        self.pipIds = [2, 6, 10, 14, 18] #joint below it
        self.jointList = [[4,3,2],[8,7,6], [12,11,10], [16,15,14], [20,19,18]]  # FIX: was jointlist (lowercase L)
        self.landmarks = []
        self.results = None

    # FIX: this method was missing, so detector.findHands() crashed the program
    def findHands(self, img, draw=True):
        """Run MediaPipe on the frame and (optionally) draw the hand skeleton"""
        imgRGB = cv.cvtColor(img, cv.COLOR_BGR2RGB)   # MediaPipe wants RGB, OpenCV gives BGR
        self.results = self.hands.process(imgRGB)     # save results so findPosition() can use them
        if draw and self.results.multi_hand_landmarks:
            for handLms in self.results.multi_hand_landmarks:
                self.mpDraw.draw_landmarks(img, handLms, self.mpHands.HAND_CONNECTIONS)
        return img

    def findPosition(self, img, handNo=0, draw=True):
        """Get landmark positions for a specific hand"""
        self.landmarks = []
        if self.results and self.results.multi_hand_landmarks:
            if handNo < len(self.results.multi_hand_landmarks):
                myHand = self.results.multi_hand_landmarks[handNo]
                for id, lm in enumerate(myHand.landmark):
                    h, w, c = img.shape
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    self.landmarks.append([id, cx, cy])
                    if draw:
                        cv.circle(img, (cx, cy), 5, (255, 0, 255), cv.FILLED)
        return self.landmarks

    def getDistance(self, id1, id2):
        return math.sqrt((self.landmarks[id1][1]-self.landmarks[id2][1])**2 + (self.landmarks[id1][2]-self.landmarks[id2][2])**2)

    def fingersUp(self):
        """
        Custom fingersUp function - returns list of which fingers are curled
        Returns: [thumb, index, middle, ring, pinky] where 0=up (straight), 1=down (curled)
        """
        fingers = []

        if len(self.landmarks) != 0:
            # FIX: thumb check now measures from the base of the pinky (landmark 17).
            # When the thumb folds across the palm, its tip gets CLOSER to the pinky.
            # (Measuring from the wrist made the thumb read as "up" almost all the time.)
            thumbTipDistance = self.getDistance(self.tipIds[0], 17)
            thumbIpDistance = self.getDistance(self.dipIds[0], 17)
            if thumbTipDistance > thumbIpDistance:
                fingers.append(0)  # Thumb is UP (open)
            else:
                fingers.append(1)  # Thumb is DOWN (folded)

            # Four fingers - finger is UP if tip is farther from wrist than both DIP and PIP
            for id in range(1, 5):
                tipDistance = self.getDistance(self.tipIds[id], 0)
                dipDistance = self.getDistance(self.dipIds[id], 0)
                pipDistance = self.getDistance(self.pipIds[id], 0)

                if tipDistance > dipDistance and tipDistance > pipDistance:
                    fingers.append(0)  # Finger is UP
                else:
                    fingers.append(1)  # Finger is DOWN

        return fingers

    def getAngles(self):
        """Angle at each finger joint, in degrees. Returns [] if no hand."""
        angleList = []  # FIX: created before the loop so it exists even with no hand
        if not (self.results and self.results.multi_hand_landmarks):
            return angleList
        # Loop through hands
        for hand in self.results.multi_hand_landmarks:
            angleList = []
            #Loop through joint sets
            for joint in self.jointList:
                a = np.array([hand.landmark[joint[0]].x,
                    hand.landmark[joint[0]].y]) # First coord
                b = np.array([hand.landmark[joint[1]].x,
                    hand.landmark[joint[1]].y]) # Second coord
                c = np.array([hand.landmark[joint[2]].x,
                    hand.landmark[joint[2]].y]) # Third coord

                radians = np.arctan2(c[1] - b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
                angle = np.abs(radians*180.0/np.pi)

                if angle > 180.0:
                    angle = 360-angle

                angleList.append(angle)
        return angleList

    def calculate_hand_rotation(self):
        """Calculate hand rotation angle - returns 0 if no hand detected"""
        if len(self.landmarks) < 18:  # Need at least 18 landmarks for calculation
            return 0

        # Get key points for rotation calculation (landmarks are [id, x, y])
        index_mcp = self.landmarks[5]   # [5, x, y]
        pinky_mcp = self.landmarks[17]  # [17, x, y]

        # Vector across the knuckles (index to pinky)
        knuckle_vector = np.array([
            pinky_mcp[1] - index_mcp[1],  # x difference
            pinky_mcp[2] - index_mcp[2]   # y difference
        ])

        # Calculate rotation angle from knuckle vector
        roll = math.atan2(knuckle_vector[1], knuckle_vector[0]) * 180 / math.pi

        # Normalize to 0-180 degrees for servo control
        if roll < 0:
            roll += 360
        if roll > 180:
            roll = 360 - roll

        # Map to servo range (0-180)
        roll = max(0, min(180, roll))

        return roll

cap = cv.VideoCapture(0)
detector = HandDetector(maxHands=1, detectionCon=0.7)


# For FPS calculation
pTime = 0

while cap.isOpened():
    success, frame = cap.read()
    # FIX: skip the frame if the camera didn't return one (stops a crash)
    if not success:
        continue

    # Flip on horizontal (mirror view)
    image = cv.flip(frame, 1)

    # FIX: findHands() now does the RGB conversion and MediaPipe processing,
    # so the old manual conversion / hands.process() block is gone
    image = detector.findHands(image)
    lmList = detector.findPosition(image, draw=False)

    # Rendering results
    # Angle-based control (switch to this instead of fingersUp if you want):
    '''
    angleList = detector.getAngles()
    for i, e in enumerate(angleList):
        moveServoAngle(e, [thumbPin, pointerPin, middlePin, ringPin, pinkyPin][i])
    '''

    # Using the fingersUp function to move the servos
    fingers = detector.fingersUp()
    for i, e in enumerate(fingers):
        moveServoBool(e, [thumbPin, pointerPin, middlePin, ringPin, pinkyPin][i])

    # FIX: moved out of the for loop (it was running 5 times per frame).
    # If the thumb is folded, swing the thumb joint to 90, otherwise keep it at 180
    if fingers and fingers[0] == 1:
        thumbJoint.write(90)
    else:
        thumbJoint.write(180)

    # Hand rotation (use the first detected hand)
    # FIX: only move the wrist when a hand is visible, so it holds its last
    # position instead of snapping to 0 when your hand leaves the frame
    if lmList:
        hand_rotation = detector.calculate_hand_rotation()
        rotationPin.write(hand_rotation)

    # Show image
    cv.imshow('Hand Tracking', image)

    # Break on 'q' key press
    if cv.waitKey(10) & 0xFF == ord('q'):
        break

cap.release()
cv.destroyAllWindows()
board.exit()  # FIX: release the Arduino's serial port when you quit
