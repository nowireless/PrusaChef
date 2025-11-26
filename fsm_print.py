#! /usr/bin/env python3

import serial
import os
import sys
import time
from enum import Enum
from datetime import datetime
# from flask import Flask
import subprocess
import requests


from transitions import Machine


# app = Flask(__name__)


# class ChefPrusaState(object):
#     states = [
#         "EnterIdle"
#         "StirA", "StirB", "StirC"
#     ]

servo = serial.Serial('/dev/cu.usbmodem2101', 9600)

def servoIn():
    print("SERVO IN")
    servo.write("in\n".encode())

def servoOut():
    print("SERVO OUT")
    servo.write("out\n".encode())


ser = serial.Serial('/dev/cu.usbmodem101', 115200)

def sendFile(file):
    print(f'Sending file: {file}')
    with open(file, 'r') as f:
        gcodeToSend = f.readlines()

    sendCommands(gcodeToSend)

def sendCommands(gcodeToSend):
    for line in gcodeToSend:
        if line == "" or not (line[0] == "M" or line[0] == "G"):
            print("-->Empty Line:", line)
            continue
        
        print("-->Printer:", line)
        ser.write((line + "\n").encode())

        # Send, and wait for ok
        while True:
            resp = ser.readline().decode().strip()
            print("<--Printer:", resp)
            

            if resp in ["ok", "Done printing file"]:
                break


def runPath(path):
    print(f"-->Printer: Running path: {path}")
    time.sleep(1.0)
    print(f"-->Printer: Done with path: {path}")

def getButtonState():
    try:
        print("Doing get on: http://192.168.4.1/button")
        r = requests.get("http://192.168.4.1/button")
        print(f"  Status: {r.status_code}")
        print(f"  JSON: {r.json()}")
        return r.json()["state"]
    except:
        return False
    
def doThrow():
    print("Doing get on: http://192.168.4.1/button")
    r = requests.get("http://192.168.4.1/trigger")
    print(f"  Status: {r.status_code}")
    print(f"  JSON: {r.json()}")
    time.sleep(10)


#
# Enums
#

class HighLevelState(Enum):
    Stir = 1
    WarmA = 2
    WarmB = 3
    WarmC = 4
    Dispense = 5
    Drop = 6


class StirStates(Enum):
    StirA = 1
    StirB = 2
    StirC = 3

#
# Constants
#
COOK_TIME_SECONDS = 10*60

Y_ZONE_A = 0
Y_ZONE_B = 68
Y_ZONE_C = 130

Y_ZONE_SHAKE_A = Y_ZONE_A + 50
Y_ZONE_SHAKE_B = Y_ZONE_B + 50
Y_ZONE_SHAKE_C = Y_ZONE_C + 50

X_SPATULA_COOKING_START = 250
X_SPATULA_COOKING_JUST_BEFORE_START = 210
X_SPATULA_COOKING_COOKING_END = 110
X_SPATULA_COOKING_END = 80
X_DISPENSE_SPOT_1=80#80+16*4-20
X_DISPENSE_SPOT_2=0 #80+16*3-20
X_DISPENSE_SPOT_3=80+16*2-20
X_DISPENSE_SPOT_4=80+16*1-20
X_DISPENSE_SPOT_5=80+16*0-20

X_SAFE_SPOT=200

X_SPATULA_SHAKE_START = 50
X_SPATULA_SHAKE_END = 40

Z_DOWN = 0
Z_LIFT = 50


#
# State data
#

currentHighLevelState = HighLevelState.Stir
wantedHighLevelState = HighLevelState.Stir

# Stir
stirState = StirStates.StirA
doSalt = False

class StirZones(Enum):
    A = 1
    B = 2
    C = 3

# TODO need to figure out the start time, just assume stuff is cooking, so we advance when a zone is ready
startedCooking = {
    StirZones.A:  time.time() - COOK_TIME_SECONDS,
    StirZones.B:  time.time() - COOK_TIME_SECONDS,
    StirZones.C:  time.time() - COOK_TIME_SECONDS,
}

# Warming
class WarmingZone(Enum):
    A = 1
    B = 2
    C = 3

warmingZones = {
    WarmingZone.A: 4,
    WarmingZone.B: 4,
    WarmingZone.C: 4,
}
warmedOrder = [
    (WarmingZone.A, 4),
    (WarmingZone.B, 4),
    (WarmingZone.C, 4),

    (WarmingZone.A, 3),
    (WarmingZone.B, 3),
    (WarmingZone.C, 3),

    (WarmingZone.A, 2),
    (WarmingZone.B, 2),
    (WarmingZone.C, 2),


    (WarmingZone.A, 1),
    (WarmingZone.B, 1),
    (WarmingZone.C, 1),
]

# Button
lastButton = False


#
# Main
#

# servoIn()
# servoIn()

# time.sleep(4)
# servoOut()
# time.sleep(4)
# servoIn()
# exit(0)

# Send GCode setup
sendFile("./setup.gcode")

while True:
    print()
    print()
    print()

    print("Stir State")
    print(f"  {stirState}")
    print(f"  Do Salt: {doSalt}")
    print("Started cooking seconds ago")
    print(f"  A: {time.time()- startedCooking[StirZones.A] if startedCooking[StirZones.A] is not None else "none"}")
    print(f"  B: {time.time()- startedCooking[StirZones.B] if startedCooking[StirZones.B] is not None else "none"}")
    print(f"  C: {time.time()- startedCooking[StirZones.C] if startedCooking[StirZones.C] is not None else "none"}")

    print(f"Warming zone fullness")
    print(f"  A: {warmingZones[WarmingZone.A]}/4")
    print(f"  B: {warmingZones[WarmingZone.B]}/4")
    print(f"  C: {warmingZones[WarmingZone.C]}/4")

    print(f"Warmed order")
    print(f"  Oldest: {warmedOrder[0]}")
    print(f"  Newest: {warmedOrder[-1]}")
    print(f"  Size: {len(warmedOrder)}")

    #
    # Read world
    #

    # TODO read from arduino or something
    # buttonPressed = False
    # with open('button', 'r') as f:
    #     if f.readline().strip() == "1":
    #         buttonPressed = True
    # print(f"Button Press")
    # print(f"  {buttonPressed}")
    buttonPressed = getButtonState()


    #
    # Force Transitions between high level states
    #

    if currentHighLevelState is HighLevelState.Stir:
        # Check Zones cooking time
        # Lowest priority
        now = time.time()
        if startedCooking[StirZones.A] is not None and (now - startedCooking[StirZones.A]) > COOK_TIME_SECONDS and warmingZones[WarmingZone.A] < 4:
            print("CHANGE: Onion in stir zone A is cooked and warming zone A is not full, going to warm A")
            currentHighLevelState = HighLevelState.WarmA
        elif startedCooking[StirZones.B] is not None and (now - startedCooking[StirZones.B]) > COOK_TIME_SECONDS and warmingZones[WarmingZone.B] < 4:
            print("CHANGE: Onion in stir zone B is cooked and warming zone B is not full, going to warm A")
            currentHighLevelState = HighLevelState.WarmB
        elif startedCooking[StirZones.C] is not None and (now - startedCooking[StirZones.C]) > COOK_TIME_SECONDS and warmingZones[WarmingZone.C] < 4:
            print("CHANGE: Onion in stir zone C is cooked and warming zone C is not full, going to warm C")
            currentHighLevelState = HighLevelState.WarmC

        # Drop new onion
        # TODO when it dropes it doesn't go into a zone, sooo whatever
        if startedCooking[StirZones.A] is None:
            print("CHANGE: There is no onion in stir zone A, going to drop!")
            startedCooking[StirZones.A] = time.time()
            currentHighLevelState = HighLevelState.Drop
        elif startedCooking[StirZones.B] is None:
            print("CHANGE: There is no onion in stir zone B, going to drop!")
            startedCooking[StirZones.B] = time.time()
            currentHighLevelState = HighLevelState.Drop
        elif startedCooking[StirZones.C] is None:
            print("CHANGE: There is no onion in stir zone C, going to drop!")
            startedCooking[StirZones.C] = time.time()
            currentHighLevelState = HighLevelState.Drop


        # Button Pressed
        # Highest priority
        if not lastButton and buttonPressed:
            print("CHANGE: Button pressed, going to dispense")
            subprocess.run(["say", "onion", "onions", "onions"])
            currentHighLevelState = HighLevelState.Dispense
        lastButton = buttonPressed

    # DEBUG
    # time.sleep(1)
    # continue

    print(f'Current High Level State: {currentHighLevelState}')
    if currentHighLevelState is HighLevelState.Stir:
        print(f'  Stirring: {stirState}')
        # time.sleep(1)
        # continue
        if stirState is StirStates.StirA:
            # Stir A
            print(f'    Stirring A')

            # RUN PATH
            # runPath("StirA")

            sendCommands([
                # Move to start
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_START} Z{Z_DOWN} F4000',

                # Move to cooking end
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_COOKING_END} Z{Z_DOWN} F4000',

                # Move move up
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_COOKING_END} Z{Z_LIFT} F4000',

                # Move lifted up to end
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_END} Z{Z_LIFT} F4000',

                # Down
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_END} Z{Z_DOWN} F4000',

                # GO back to a little before start
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_JUST_BEFORE_START} Z{Z_DOWN} F4000',

                # Up
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_JUST_BEFORE_START} Z{Z_LIFT} F4000',

                # BACK but up
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_START} Z{Z_LIFT} F4000',

                # SHAKE
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_A} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                

                # Start
                f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_START} Z{Z_DOWN} F4000',

                # Wait
                "M400"
            ])

            stirState = StirStates.StirB
            if doSalt:
                doSalt = False
        elif stirState is StirStates.StirB:
            # Stir B
            print(f'    Stirring B')

            # RUN PATH
            # runPath("StirB")

            sendCommands([
                # Move to start
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_START} Z{Z_DOWN} F4000',

                # Move to cooking end
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_COOKING_END} Z{Z_DOWN} F4000',

                # Move move up
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_COOKING_END} Z{Z_LIFT} F4000',

                # Move lifted up to end
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_END} Z{Z_LIFT} F4000',

                # Down
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_END} Z{Z_DOWN} F4000',

                # GO back to a little before start
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_JUST_BEFORE_START} Z{Z_DOWN} F4000',

                # Up
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_JUST_BEFORE_START} Z{Z_LIFT} F4000',

                # BACK but up
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_START} Z{Z_LIFT} F4000',

                # SHAKE
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_B} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
               

                # Start
                f'G1 Y{Y_ZONE_B} X{X_SPATULA_COOKING_START} Z{Z_DOWN} F4000',

                # Wait
                "M400"
            ])

            stirState = StirStates.StirC
            if doSalt:
                doSalt = False

        elif stirState is StirStates.StirC:
            # Stir B
            print(f'    Stirring C')

            # RUN PATH
            sendCommands([
                # Move to start
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_START} Z{Z_DOWN} F4000',

                # Move to cooking end
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_COOKING_END} Z{Z_DOWN} F4000',

                # Move move up
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_COOKING_END} Z{Z_LIFT} F4000',

                # Move lifted up to end
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_END} Z{Z_LIFT} F4000',

                # Down
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_END} Z{Z_DOWN} F4000',

                # GO back to a little before start
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_JUST_BEFORE_START} Z{Z_DOWN} F4000',

                # Up
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_JUST_BEFORE_START} Z{Z_LIFT} F4000',

                # BACK but up
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_START} Z{Z_LIFT} F4000',

                # SHAKE
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000'  if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000'  if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000'  if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000'  if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000'  if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_START} Z{Z_LIFT} F4000' if doSalt else "",
                f'G1 Y{Y_ZONE_SHAKE_C} X{X_SPATULA_SHAKE_END} Z{Z_LIFT} F4000' if doSalt else "",

                # Start
                f'G1 Y{Y_ZONE_C} X{X_SPATULA_COOKING_START} Z{Z_DOWN} F4000',

                # Wait
                "M400"
            ])

            stirState = StirStates.StirA

            if doSalt:
                doSalt = False

        else:
            print(f'Unknown last stir state: {stirState}')
            continue

    elif currentHighLevelState is HighLevelState.Drop:
        print(f'  Moving to safe zone!')
        sendCommands([
            # Up
            f'G1 Z{Z_LIFT} F4000',
            f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_START} Z{Z_LIFT} F4000',
            f'G1 Y{Y_ZONE_A} X{X_SPATULA_COOKING_START} Z{Z_DOWN} F4000',
            # Wait
            "M400"
        ])

        print(f'  Dropping!!')
        # TODO issue command to drop!
        subprocess.run(["say", "yote", "the", "onion"])

        print(f' Waiting for drop to complete...')
        time.sleep(15)

        servoOut()
        time.sleep(3)
        servoIn()

        print(f' Done waiting!')

        currentHighLevelState = HighLevelState.Stir
        doSalt = True

    elif currentHighLevelState is HighLevelState.WarmA:
        print(f'  Last Stirred: {stirState}')
        if warmingZones[WarmingZone.A] == 3:
            # RUN PATH
            runPath("WarmA1")
            warmedOrder.append((WarmingZone.A, 1))
        elif  warmingZones[WarmingZone.A] == 2:
            # RUN PATH
            runPath("WarmA2")
            warmedOrder.append((WarmingZone.A, 2))
        elif  warmingZones[WarmingZone.A] == 1:
            # RUN PATH
            runPath("WarmA3")
            warmedOrder.append((WarmingZone.A, 3))
        elif  warmingZones[WarmingZone.A] == 0:
            # RUN PATH
            runPath("WarmA4")
            warmedOrder.append((WarmingZone.A, 4))
        else:
            print(f'Uhhhh the warming zone A is full, why did you drop an onion')
            continue
        
        # Advance
        warmingZones[WarmingZone.A] += 1
        startedCooking[StirZones.A] = None
        currentHighLevelState = HighLevelState.Stir

    elif currentHighLevelState is HighLevelState.WarmB:
        if warmingZones[WarmingZone.B] == 3:
            # RUN PATH
            runPath("WarmB1")
            warmedOrder.append((WarmingZone.B, 1))
        elif  warmingZones[WarmingZone.B] == 2:
            # RUN PATH
            runPath("WarmB2")
            warmedOrder.append((WarmingZone.B, 2))
        elif  warmingZones[WarmingZone.B] == 1:
            # RUN PATH
            runPath("WarmB3")
            warmedOrder.append((WarmingZone.B, 3))
        elif  warmingZones[WarmingZone.B] == 0:
            # RUN PATH
            runPath("WarmB4")
            warmedOrder.append((WarmingZone.B, 4))
        else:
            print(f'Uhhhh the warming zone B is full, why did you drop an onion')
            continue
        # Advance
        warmingZones[WarmingZone.B] += 1
        startedCooking[StirZones.B] = None
        currentHighLevelState = HighLevelState.Stir

    elif currentHighLevelState is HighLevelState.WarmC:
        if warmingZones[WarmingZone.C] == 3:
            # RUN PATH
            runPath("WarmC1")
            warmedOrder.append((WarmingZone.C, 1))
        elif  warmingZones[WarmingZone.C] == 2:
            # RUN PATH
            runPath("WarmC2")
            warmedOrder.append((WarmingZone.C, 2))
        elif  warmingZones[WarmingZone.C] == 1:
            # RUN PATH
            runPath("WarmC3")
            warmedOrder.append((WarmingZone.C, 3))
        elif  warmingZones[WarmingZone.C] == 0:
            # RUN PATH
            runPath("WarmC4")
            warmedOrder.append((WarmingZone.C, 4))
        else:
            print(f'Uhhhh the warming zone C is full, why did you drop an onion')
            continue

        # Advance
        warmingZones[WarmingZone.C] += 1
        startedCooking[StirZones.C] = None
        currentHighLevelState = HighLevelState.Stir

    elif currentHighLevelState is HighLevelState.Dispense:
        oldestWarmedZone, oldestWarmedSlot = warmedOrder.pop(0)
        print(f"  Oldest Warmed Zone: {oldestWarmedZone}:{oldestWarmedSlot}")

        if oldestWarmedZone == WarmingZone.A:
            if warmingZones[WarmingZone.A] == 4:
                # RUN PATH
                print("  DispenseA1")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_1} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_1} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_2} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_1} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.A] == 3:
                # RUN PATH
                print("  DispenseA2")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_2} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_2} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_3} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_2} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.A] == 2:
                # RUN PATH
                print("  DispenseA3")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_3} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_3} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_3} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.A] == 1:
                # RUN PATH
                print("  DispenseA4")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_5} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            else:
                print(f'Uhhhh the warming zone A is empty, whyyyyy')
                continue

            warmingZones[WarmingZone.A] -= 1
            currentHighLevelState = HighLevelState.Stir
        elif oldestWarmedZone == WarmingZone.B:
            if warmingZones[WarmingZone.B] == 4:
                # RUN PATH
                print("DispenseB1")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_1} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_1} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_2} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_1} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.B] == 3:
                # RUN PATH
                print("DispenseB2")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_2} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_2} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_3} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_2} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.B] == 2:
                # RUN PATH
                print("DispenseB3")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_3} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_3} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_4} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_3} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.B] == 1:
                # RUN PATH
                print("DispenseB4")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_4} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_4} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_5} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_B} X{X_DISPENSE_SPOT_4} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            else:
                print(f'Uhhhh the warming zone C is empty, whyyyyy')
                continue

            print("  Reducing Zone B")
            warmingZones[WarmingZone.B] -= 1
            currentHighLevelState = HighLevelState.Stir
        elif oldestWarmedZone == WarmingZone.C:
            if warmingZones[WarmingZone.C] == 4:
                # RUN PATH
                print("DispenseC1")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_1} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_1} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_2} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_1} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.C] == 3:
                # RUN PATH
                print("DispenseC2")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_2} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_2} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_3} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_C} X{X_DISPENSE_SPOT_2} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.C] == 2:
                # RUN PATH
                print("DispenseC3")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_3} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_3} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_3} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            elif  warmingZones[WarmingZone.C] == 1:
                # RUN PATH
                print("DispenseC4")
                sendCommands([
                    # PUSH
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_LIFT} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_5} Z{Z_DOWN} F4000',
                    f'G1 Y{Y_ZONE_A} X{X_DISPENSE_SPOT_4} Z{Z_LIFT} F4000',
                    # Wait
                    "M400"
                ])
            else:
                print(f'Uhhhh the warming zone C is empty, whyyyyy')
                continue
            print("  Reducing Zone C")
            warmingZones[WarmingZone.C] -= 1
            currentHighLevelState = HighLevelState.Stir
            
        print(f"  Moving to safe spot")
        sendCommands([
            # Up
            f'G1 Z{Z_LIFT} F4000',
            f'G1 Y{Y_ZONE_B} X{X_SAFE_SPOT} Z{Z_LIFT} F4000',
            # Wait
            "M400"
        ])

        print(f"  Firing!!!!!!!")
        doThrow()
        # time.sleep(5)

        
    else:
        print(f'Unknown current high level state: {currentHighLevelState}')


    # TODO one shot it
    # exit(0)
