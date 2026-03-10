import random, time, json
import paho.mqtt.client as mqtt

client = mqtt.Client()
client.connect("mqtt", 1883, 60)

while True:
    data = {
        "soil_moisture": random.randint(10, 90),
        "temperature": random.uniform(15, 35),
        "humidity": random.uniform(30, 80),
        "light_intensity": random.randint(100, 1000),
        "co2": random.randint(300, 2000)
    }
    payload = json.dumps(data)
    client.publish("telemetry/sensors", payload)
    print("Published:", payload)
    time.sleep(5)