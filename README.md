# AeroFlow -- Sensor-Based Respiratory Exergame System

## Overview

**AeroFlow** is a hardware--software prototype designed to capture
airflow strength and breath capacity using sensors and translate them
into real-time game mechanics.

The system integrates an **Arduino-based respiratory sensing device**
with a **Python/Pygame game engine**, allowing players to interact with
the game through breathing actions such as blowing air or sustaining
airflow.

This project demonstrates **embedded systems engineering, sensor
integration, real-time communication, and game-based feedback design**.

------------------------------------------------------------------------

## Explanation and Demo 
The following video promotes the project as a product and provides a clear vision for marketing it:
[AeroFlow digital By Amine.](https://youtu.be/X46OHz7HsM8?is=aDAlvbYk6jnVJsWI) 

The following video gives an overview of the project:
[Aeroflow digital project: Overview](https://youtu.be/rZqr4sjS_cE?is=H7IXfeHSIXeL3Z1N)

The following video is an explanatory video (part 1):
https://youtu.be/C_OuEyC8v5s?is=gw86YUkZGezHJj-W 

The following video is an explanatory video (part 2):
https://youtu.be/qA6rl6FT4-Y?is=4TW2toE-wAP_sWVx
   
The following video is an explanatory video (part 3}:
https://youtu.be/USkxATUBlII?is=dzly3X5iqY8ExVE0 



------------------------------------------------------------------------

## System Architecture

Airflow / Pressure Sensors\
↓\
Arduino\
(Signal Processing)\
↓\
Serial Communication\
↓\
Python Game Engine (Pygame)\
↓\
Real-Time Gameplay Feedback

The Arduino device captures airflow data and sends it through serial
communication to the Python application, where the signals are
translated into game events.

------------------------------------------------------------------------

## Features

-   Custom **Arduino-based respiratory sensing device**
-   Real-time **sensor-to-game interaction**
-   Dual control modes:
    -   Sensor-based gameplay
    -   Keyboard fallback for debugging
-   Breathing strength detection
-   Sustained airflow challenge
-   Visual feedback progress bar
-   Enemy defeat mechanic based on breath duration
-   Game scoring system
-   Audio-visual feedback system

------------------------------------------------------------------------

## Gameplay Mechanics

### Mode 1 -- Airflow Trigger

A short burst of airflow triggers a jump action in the game.

### Mode 2 -- Breath-Hold Challenge

The player must maintain a sustained airflow for a specific duration to
defeat an enemy.

A progress bar visualizes the breathing effort in real time.

------------------------------------------------------------------------

## Hardware Components

-   Arduino microcontroller
-   Airflow / pressure sensors
-   USB serial communication
-   Custom sensor housing (prototype)

------------------------------------------------------------------------

## Software Stack

-   Python
-   Pygame
-   PySerial
-   Arduino IDE

------------------------------------------------------------------------

## Project Structure

Game/ │ ├── main.py \# Main game loop ├── character.py \# Player
mechanics ├── connection.py \# Arduino serial communication │ ├──
AeroFlow1.ino \# Arduino sensor program ├── AeroFlow2.ino \# Alternative
sensor logic │ ├── images/ \# Game assets ├── sound/ \# Audio effects │
└── README.md

------------------------------------------------------------------------

## Installation

### 1. Clone the repository

git clone https://github.com/YOUR_USERNAME/aeroflow-exergame.git\
cd aeroflow-exergame

------------------------------------------------------------------------

### 2. Create and activate virtual environment (Windows)

python -m venv venv\
venv`\Scripts`{=tex}`\activate`{=tex}

------------------------------------------------------------------------

### 3. Install dependencies

pip install pygame pyserial

------------------------------------------------------------------------

### 4. Upload Arduino code

Open and upload **AeroFlow1.ino** using the Arduino IDE.

Make sure the correct COM port is selected.

------------------------------------------------------------------------

### 5. Run the game

python main.py

------------------------------------------------------------------------

## Controls

  Action                      Control
  --------------------------- -------------------
  Jump                        Up Arrow
  Shoot / Enemy interaction   Q key
  Sensor Jump                 Air blow
  Breath Challenge            Sustained airflow

------------------------------------------------------------------------

## Engineering Approach

The project was developed using an iterative engineering approach:

1.  Sensor calibration and airflow detection
2.  Signal thresholding and stability filtering
3.  Serial data streaming between Arduino and Python
4.  Game mechanics integration
5.  Real-time feedback visualization
6.  System debugging and performance tuning

------------------------------------------------------------------------

## Limitations

-   Prototype-level airflow sensing
-   Threshold calibration required for different users
-   Not ready to be promoted as a medical device

------------------------------------------------------------------------

## Future Improvements

-   Machine learning-based airflow classification
-   Adaptive difficulty based on respiratory strength
-   Mobile or web-based game interface
-   Improved airflow sensor accuracy
-   Expanded gameplay modes

------------------------------------------------------------------------

## Author

**Mohamed Amine Saoud**\
Data Science Student \| Embedded Systems Enthusiast \| Interactive
Systems Development
