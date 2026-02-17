// ====== Global vars ======
int mode = 0;  // MANUALLY SET MODE HERE: 0=IDLE, 1=Mode1, 2=Mode2
// Add these global variables for timing
unsigned long lastOutputTime = 0;
const unsigned long outputInterval = 100; // 100ms interval
// ======== VIBRATION SENSORS ========
const int sensorA = A0;
const int sensorB = A1;
const int maxLogs = 1200;
int logValues[maxLogs];
int logIndex = 0;
int maxValue = 0;

//Water sesnor variables
const int waterSensorPin = A2;
// Water sensor counting
int currentStateBlow = -1;
bool countingWindowActive = false;
bool endingWindowActive = false;
unsigned long countingEndTime = 0;
int blow_count = 0;
int lastValue = -1;   // Start unknown state
int alternationCount = 0;
bool blow_count_recorded = false ;
unsigned long lastBlowRecordTime = 0;  // store when last blow count was recorded
const unsigned long BLOW_DISPLAY_TIMEOUT = 30000; // 30 seconds timeout

// LEDs
const int ledPins[] = {4, 5, 6, 7};
//LED 4 is blue, LED 5 is Green, LED 6 is Yellow, and LED 7 is Red. 
const int numLeds = 4;

unsigned long lastBlinkTime = 0;
int blinkIndex = 0;
const unsigned long blinkInterval = 250;  // ms



// IR Sensor Pairs
const int IR_PIN2 = 2;
const int IR_PIN3 = 3;
const int IR_PIN18 = 18;
const int IR_PIN19 = 19;
const int IR_PIN20 = 20;
const int IR_PIN21 = 21;

// Physical measurements
float upwardTimeAB = 0.0;
float upwardTimeBC = 0.0;
float timeAB_sec = 0.0;
float timeBC_sec = 0.0;
float timeStartLevelA = 0.0;
float timeStartLevelB = 0.0;
float timeStartLevelC = 0.0;
float timeLevelA = 0.0;
float timeLevelB = 0.0;
float timeLevelC = 0.0;
unsigned long mode2StartTime = 0;
bool mode2Active = false;
const float distanceAB = 0.10; //10 cm
const float distanceBC = 0.10; //10 cm
float velocityAB = 0.0;
float velocityBC = 0.0;
float deltaTime = 0.0;
float acceleration = 0.0;
float upwardStartTimeAB = 0.0;
float upwardStartTimeBC = 0.0;

// Extra variables
bool BallUpOrDown = true;
int levelMeasurement = 0;
bool vibrationWindowActive = false;

// Flags for monitoring A_TOP
bool aTopUpPrinted = false;
bool aTopDownPrinted = false;

void RESET() {
    BallUpOrDown = true;
    levelMeasurement = 0;
    upwardTimeAB = 0.0;
    upwardTimeBC = 0.0;
    timeAB_sec = 0.0;
    timeBC_sec = 0.0;
    velocityAB = 0.0;
    velocityBC = 0.0;
    deltaTime = 0.0;
    acceleration = 0.0;
    vibrationWindowActive = false;
    aTopUpPrinted = false;
    aTopDownPrinted = false;
    logIndex = 0;
    Serial.flush();
}

// State machine
enum SystemState {
    REST,           // System idle, waiting for activation
    WAITING_FOR_A,  // Ready for ball at level A
    A_TRIGGERED,    // Ball detected at level A
    AB_UP,          // Ball moving from A to B
    BC_UP,          // Ball moving from B to C
    TOP,            // Ball at highest point
    B_TRIGGERED,    // Ball detected at level B
    CB_DOWN,        // Ball moving from C to B
    BA_DOWN,        // Ball moving from B to A
    A_BOT,          // Ball at bottom of A
    A_TOP,          // Ball at top of A
    B_BOT,          // Ball at bottom of B
    B_TOP,          // Ball at top of B
    C_BOT           // Ball at bottom of C
};
SystemState currentState = WAITING_FOR_A;

void setup() {
    Serial.begin(115200);
    pinMode(IR_PIN2, INPUT_PULLUP);
    pinMode(IR_PIN3, INPUT_PULLUP);
    pinMode(IR_PIN18, INPUT_PULLUP);
    pinMode(IR_PIN19, INPUT_PULLUP);
    pinMode(IR_PIN20, INPUT_PULLUP);
    pinMode(IR_PIN21, INPUT_PULLUP);
    pinMode(waterSensorPin, INPUT);
    //LED setup 
    for (int i = 0; i < numLeds; i++) {
    pinMode(ledPins[i], OUTPUT);
    digitalWrite(ledPins[i], LOW);
  }

    
}

void loop() {
    unsigned long currentMillis = millis(); //for LEDs

    //  READ SENSORS 
    bool aBottom = digitalRead(IR_PIN2) == LOW;
    bool aTop = digitalRead(IR_PIN3) == LOW;
    bool bBottom = digitalRead(IR_PIN18) == LOW;
    bool bTop = digitalRead(IR_PIN19) == LOW;
    bool cBottom = digitalRead(IR_PIN20) == LOW;
    bool cTop = digitalRead(IR_PIN21) == LOW;
    
    //water flow sesnor value reading
    int raw_value = analogRead(waterSensorPin);
    currentStateBlow = (raw_value > 800) ? 1 : (raw_value < 100 ? 0 : -1);

    //HANDLE SERIAL COMMANDS 
    if (Serial.available()) {
        String cmd = Serial.readStringUntil('\n');
        cmd.trim();
        
        if (cmd.startsWith("1")) {
            mode = 1;
            RESET();
            currentState = WAITING_FOR_A;
        }
        else if (cmd.startsWith("2")) {
            mode = 2;
            RESET();
            currentState = WAITING_FOR_A;
        }
        else if (cmd == "IDLE") {
            mode = 0;
            currentState = REST;
        }
    }
    // === MODE 2 ACTIVATION (ALWAYS CHECK) ===
    if (mode == 2 && !mode2Active) {
        mode2StartTime = millis();
        mode2Active = true;
    }
    
    // === STATE MACHINE (ONLY IN ACTIVE MODES) ===
    if (mode == 1 || mode == 2) {
        // --- State machine ---
        switch (currentState) {

            case WAITING_FOR_A:
                if (aBottom && !aTop) {
                    if(mode == 1){
                        upwardStartTimeAB = millis();
                        blow_count_recorded = false ;
                        countingWindowActive = true;
                        endingWindowActive = false;
                        alternationCount = 0;
                        lastValue = currentStateBlow; // initialize
                    }
                    if(mode == 2 && mode2Active) {
                        timeStartLevelA = millis();
                    }
                    currentState = A_BOT;
                }
                break;

            case A_BOT:
                if (aBottom && aTop) {
                    BallUpOrDown = true;
                    currentState = A_TRIGGERED;
                }
                else if (!aBottom && !aTop) { 
                    if(mode == 2 && mode2Active) {
                        timeLevelA += millis() - timeStartLevelA;
                        currentState = WAITING_FOR_A;
                    }
                    BallUpOrDown = false;
                    if(mode == 1)
                    {
                      currentState = REST;
                    }
                    
                   
                }
                 
                break;

            case A_TRIGGERED:
                if (!aBottom && aTop) {
                    BallUpOrDown = true;
                    currentState = A_TOP;
                }
                else if (aBottom && !aTop) {
                    BallUpOrDown = false;
                    currentState = A_BOT;
                }
                break;

            case A_TOP:
                if (!aBottom && !aTop) {
                    BallUpOrDown = true;
                    currentState = AB_UP;
                }
                else if (aBottom && aTop) {
                    // Ball falling from top → start 1-second ending window if not already started
                    if (mode == 1 && !endingWindowActive) {
                        countingEndTime = millis();
                        endingWindowActive = true;
                        countingWindowActive = false;
                    }
                    BallUpOrDown = false;
                    currentState = A_TRIGGERED;
                }
                break;

            case AB_UP:
                if (bBottom && !bTop) {
                    if(mode == 1) {
                        levelMeasurement = 1;
                        upwardTimeAB = millis() - upwardStartTimeAB;
                        upwardStartTimeBC = millis();
                    }
                    if(mode == 2 && mode2Active) {
                        timeStartLevelB = millis();
                    }
                    BallUpOrDown = true;
                    currentState = B_BOT;
                }
                else if (!aBottom && aTop) {
                    BallUpOrDown = false;
                    currentState = A_TOP;
                }
                break;

            case B_BOT:
                if (bBottom && bTop) {
                    BallUpOrDown = true;
                    currentState = B_TRIGGERED;
                }
                else if (!bBottom && !bTop) {
                    BallUpOrDown = false;
                    currentState = BA_DOWN;
                }
                break;

            case BA_DOWN:
                if (!aBottom && aTop) {
                    BallUpOrDown = false;
                    currentState = A_TOP;
                }
                else if (bBottom && !bTop) {
                    if(mode == 2 && mode2Active){
                        timeStartLevelB = millis();
                    }
                    BallUpOrDown = true;
                    currentState = B_BOT;
                }
                break;

            case B_TRIGGERED:
                if (!bBottom && bTop) {
                    BallUpOrDown = true;
                    currentState = B_TOP;
                }
                else if (bBottom && !bTop) {
                    BallUpOrDown = false;
                    currentState = B_BOT;
                    if(mode == 2 && mode2Active){
                        timeLevelB += millis() - timeStartLevelB;
                    }
                }
                break;

            case B_TOP:
                if (!bBottom && !bTop) {
                    BallUpOrDown = true;
                    currentState = BC_UP;
                }
                else if (bBottom && bTop) {
                    BallUpOrDown = true;
                    currentState = B_TRIGGERED;
                }     
                break;

            case BC_UP:
                if (cBottom && !cTop) {
                    if(mode == 2 && mode2Active) {
                        timeStartLevelC = millis();
                    }
                    BallUpOrDown = true;
                    currentState = C_BOT;
                }
                else if (!bBottom && bTop) {
                    BallUpOrDown = false;
                    currentState = B_TOP;
                }
                break;

            case CB_DOWN:
                if (!bBottom && bTop) {
                    BallUpOrDown = false;
                    currentState = B_TOP;
                }
                else if (cBottom && !cTop) {
                    if(mode == 2 && mode2Active) {
                        timeStartLevelC = millis();   
                    }
                    BallUpOrDown = true;
                    currentState = C_BOT; 
                }
                break;

            case C_BOT:
                if (cBottom && cTop) {
                    BallUpOrDown = true;
                    currentState = TOP;
                    if(mode == 1){
                        upwardTimeBC = millis() - upwardStartTimeBC;
                        if (!vibrationWindowActive) {
                            vibrationWindowActive = true;
                            logIndex = 0;
                        }

                        // Compute physics
                        timeAB_sec = upwardTimeAB / 1000.0;
                        timeBC_sec = upwardTimeBC / 1000.0;
                        velocityAB = distanceAB / timeAB_sec;
                        velocityBC = distanceBC / timeBC_sec;
                        deltaTime = timeAB_sec + timeBC_sec;
                        acceleration = (velocityBC - velocityAB) / deltaTime;
                    }
                }   
                else if (!cBottom && !cTop) {
                    BallUpOrDown = false;
                    currentState = CB_DOWN;
                }
                break;

            case TOP:
                if (cBottom && !cTop) {
                    if(mode == 2 && mode2Active) {
                        timeLevelC += millis() - timeStartLevelC;
                    }
                    BallUpOrDown = false;
                    currentState = C_BOT;
                }
                break;

            case REST:
               

                if(mode == 1){
                    // Check if we should end counting after 100ms window
                    if (endingWindowActive && (millis() - countingEndTime > 100)) {
                        endingWindowActive = false;
                        blow_count = alternationCount;
                        blow_count_recorded = true;
                        alternationCount = 0; // reset for next session
                    }
                   
                    if(blow_count_recorded ){ 
                        if(logIndex > 0) {
                            // Compute maximum vibration from logs
                            for (int i = 0; i < logIndex; i++) {
                                if (logValues[i] > maxValue) {
                                    maxValue = logValues[i];
                                }
                            }
                        }
                        
                        // Adjust based on thresholds
                        if (maxValue > 900) maxValue /= 3;
                        else if (maxValue > 600) maxValue /= 2;

                        float X1 = blow_count;
                        float X2 = upwardTimeAB;   
                        float X3 = upwardTimeBC;
                        float X4 = acceleration;
                        float X5 = maxValue;
                        Serial.print("A:");
                        Serial.print(X1);
                        Serial.print(",");
                        Serial.print(X2);
                        Serial.print(",");
                        Serial.print(X3);
                        Serial.print(",");
                        Serial.print(X4);
                        Serial.print(",");
                        Serial.println(X5);
                        RESET();
                        currentState = WAITING_FOR_A;
                    }
                }
                break;

        } // end switch
    } //end of active mode part

    // === MODE 1 SPECIFIC CODE ===
    if (mode == 1) {
        if (countingWindowActive || endingWindowActive) {
            if (currentStateBlow != -1 && currentStateBlow != lastValue) {
                alternationCount++;
                lastValue = currentStateBlow;
            }
        }
        
        if (vibrationWindowActive && logIndex < maxLogs) {
            int valueA = analogRead(sensorA);
            int valueB = analogRead(sensorB);
            logValues[logIndex++] = valueA + valueB;
        }
    }
    if (mode2Active) {
    // Check if it's time to output data (every 100ms)
    if (millis() - lastOutputTime >= outputInterval) {
        lastOutputTime = millis();
        
        // Calculate current time in the 16-second window
        unsigned long currentTimeInWindow = millis() - mode2StartTime;
        
        // Output the current accumulated times
        Serial.print("B:");
        Serial.print(currentTimeInWindow);
        Serial.print(",");
        Serial.print(timeLevelA);
        Serial.print(",");
        Serial.print(timeLevelB);
        Serial.print(",");
        Serial.println(timeLevelC);
            // Check if 16 seconds have passed
    if (millis() - mode2StartTime >= 16000) {
        mode2Active = false;
        
        // Final output with total times
        Serial.print("B:FINAL,");
        Serial.print(timeLevelA);
        Serial.print(",");
        Serial.print(timeLevelB);
        Serial.print(",");
        Serial.println(timeLevelC);
        
        // Reset time accumulators for next session
        timeLevelA = 0;
        timeLevelB = 0;
        timeLevelC = 0;
        RESET();
        currentState = WAITING_FOR_A;
    } 
}

    }
        // 30s timeout for display mode
    if (blow_count_recorded && (currentMillis - lastBlowRecordTime > BLOW_DISPLAY_TIMEOUT)) {
        blow_count_recorded = false;
        blow_count = 0;
    }
      // =========================
    // 4. LED DISPLAY LOGIC
    // =========================
    if (!blow_count_recorded) {
        // Fun blinking pattern
        if (currentMillis - lastBlinkTime >= blinkInterval) {
            for (int i = 0; i < numLeds; i++) digitalWrite(ledPins[i], LOW);
            digitalWrite(ledPins[blinkIndex], HIGH);
            blinkIndex = (blinkIndex + 1) % numLeds;
            lastBlinkTime = currentMillis;
        }
    } else {
        // Solid LED by blow count
        for (int i = 0; i < numLeds; i++) digitalWrite(ledPins[i], LOW);
        if (blow_count < 90)       digitalWrite(ledPins[3], HIGH);
        else if (blow_count < 200) digitalWrite(ledPins[2], HIGH);
        else if (blow_count < 350) digitalWrite(ledPins[1], HIGH);
        else                       digitalWrite(ledPins[0], HIGH);
    }
} // end loop