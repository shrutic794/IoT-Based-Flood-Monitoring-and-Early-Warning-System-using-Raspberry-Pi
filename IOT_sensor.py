import time
import RPi.GPIO as GPIO
import requests

# -------- GPIO PIN SETUP --------
RAIN_SENSOR_PIN = 5        # Digital pin connected to raindrop sensor
TRIG_PIN = 17              # Ultrasonic sensor TRIG
ECHO_PIN = 27              # Ultrasonic sensor ECHO

GPIO.setmode(GPIO.BCM)
GPIO.setup(RAIN_SENSOR_PIN, GPIO.IN)
GPIO.setup(TRIG_PIN, GPIO.OUT)
GPIO.setup(ECHO_PIN, GPIO.IN)

# -------- THINGSPEAK SETUP --------
THINGSPEAK_API_KEY = "WMKNEFHI659BIXQ8"
THINGSPEAK_URL = "https://api.thingspeak.com/update"

# -------- ASK USER FOR DEPTH --------
container_depth = float(input("Enter the depth (in cm): "))

# Thresholds for ThingSpeak
warning_limit = round(container_depth * 0.60, 2)   # 60%
critical_limit = round(container_depth * 0.85, 2)  # 85%

print("\nThresholds:")
print(f"Warning Level  : {warning_limit:.1f} cm (⚠️)")
print(f"Critical Level : {critical_limit:.1f} cm (🚨)")
print("-" * 40)

# -------- FUNCTIONS --------
def is_raining():
    return GPIO.input(RAIN_SENSOR_PIN) == 0  # LOW = rain detected

def measure_water_level():
    GPIO.output(TRIG_PIN, False)
    time.sleep(0.5)

    GPIO.output(TRIG_PIN, True)
    time.sleep(0.00001)
    GPIO.output(TRIG_PIN, False)

    while GPIO.input(ECHO_PIN) == 0:
        pulse_start = time.time()

    while GPIO.input(ECHO_PIN) == 1:
        pulse_end = time.time()

    duration = pulse_end - pulse_start
    distance = duration * 17150
    distance = round(distance, 2)

    water_level = container_depth - distance
    return max(0, round(water_level, 2))

def send_to_thingspeak(water_level, warning, critical):
    payload = {
        "api_key": THINGSPEAK_API_KEY,
        "field1": water_level,
        "field2": warning,
        "field3": critical
    }
    try:
        response = requests.get(THINGSPEAK_URL, params=payload, timeout=5)
        if response.status_code == 200:
            print("✅ Data sent to ThingSpeak")
        else:
            print(f"❌ Failed to send data: {response.status_code}")
    except Exception as e:
        print(f"❌ Error sending data: {e}")

# -------- MAIN LOOP --------
try:
    while True:
        if is_raining():
            print("Rain detected! Measuring water level...")

            level = measure_water_level()
            print(f"Current Water Level: {level:.2f} cm")

            if level < warning_limit:
                print("Status: ✅ SAFE")
            elif level < critical_limit:
                print("Status: ⚠️ WARNING")
            else:
                print("Status: 🚨 CRITICAL")

            # Send to ThingSpeak
            send_to_thingspeak(level, warning_limit, critical_limit)
        else:
            print("No rain detected. System idle.")

        print("-" * 40)
        time.sleep(15)  # ThingSpeak free tier allows 1 update every 15 seconds

except KeyboardInterrupt:
    print("Exiting program...")
    GPIO.cleanup()
