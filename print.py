#! /usr/bin/env python3

import serial
import os
import sys
import time

gcodeToSend = ""

with open(sys.argv[1], 'r') as f:
    gcodeToSend = f.readlines()

with serial.Serial('/dev/cu.usbmodem1101', 115200) as ser:
    time.sleep(2)
    for line in gcodeToSend:
        if not (line[0] == "M" or line[0] == "G"):
            continue
        print("Sending", line)
        ser.write(line.encode())

        # Send, and wait for ok
        while True:
            resp = ser.readline().decode().strip()
            print("Printer:", resp)
            

            if resp in ["ok", "Done printing file"]:
                break
