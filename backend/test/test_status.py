import paho.mqtt.client as mqtt
import json
import time

TOPIC_STATUS = "roco_arm/status"

def on_connect(client, userdata, flags, rc):
    print(f"Connected with result code {rc}")
    client.subscribe(TOPIC_STATUS)

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        print(f"[Status] Received: {data}")
        client.disconnect()  # Exit after first message
    except Exception as e:
        print(f"Error decoding: {e}")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

print("Connecting to MQTT...")
client.connect("localhost", 1883, 60)
client.loop_forever()
