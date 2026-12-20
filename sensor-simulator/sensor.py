import json
import random
import time
import paho.mqtt.client as mqtt

broker = "mosquitto"
port = 1883

topic_joy = "gamepad/joystick/xy"
topic_btn = "gamepad/buttons/status"

client = mqtt.Client()

while True:
    try:
        client.connect(broker, port, 60)
        print("Verbonden met broker")
        break
    except Exception:
        print("Broker nog niet klaar, wacht 3 sec...")
        time.sleep(3)

client.loop_start()

try:
    while True:
        tijd = time.strftime("%H:%M:%S")

        # soms foute waarde sturen om filtering in node-red te testen
        if random.random() < 0.1:
            x = 999.0
        else:
            x = round(random.uniform(-1, 1), 2)

        y = round(random.uniform(-1, 1), 2)

        joy = {"controller": "gamepad1", "x": x, "y": y, "time": tijd}
        btn = {
            "controller": "gamepad1",
            "A": random.choice([0, 1]),
            "B": random.choice([0, 1]),
            "time": tijd
        }

        client.publish(topic_joy, json.dumps(joy))
        client.publish(topic_btn, json.dumps(btn))

        print("joy:", joy)
        print("btn:", btn)
        time.sleep(2)
except KeyboardInterrupt:
    client.loop_stop()
    client.disconnect()
    