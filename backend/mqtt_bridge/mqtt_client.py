import json
import paho.mqtt.client as mqtt

REQUEST_TOPIC = "roco_arm/rpc/request"
RESPONSE_TOPIC = "roco_arm/rpc/response"


class MqttBridge:
    def __init__(self, dispatcher, broker="localhost", port=1883):
        self.dispatcher = dispatcher
        self.client = mqtt.Client()

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.connect(broker, port, 60)

    def on_connect(self, client, userdata, flags, rc):
        print("MQTT connected" if rc == 0 else f"MQTT error: {rc}")
        client.subscribe(REQUEST_TOPIC)

    def on_message(self, client, userdata, msg):
        payload = None
        req_id = 0

        print(f"[MQTT] 收到消息: topic={msg.topic}, payload={msg.payload}")
        
        try:
            payload = json.loads(msg.payload.decode())
            req_id = payload.get("id", 0)
            method = payload.get("method")
            params = payload.get("params", {})

            print(f"[MQTT] 调用分发: method={method}, params={params}")

            result = self.dispatcher.dispatch(method, params)
            response = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": result
            }

        except Exception as e:
            print(f"[MQTT] 消息处理异常: {e}")
            print(f"[MQTT] 原始 Payload (repr): {repr(msg.payload)}")
            print(f"[MQTT] 原始 Payload (bytes): {msg.payload}")
            response = {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": 1000, "message": str(e)}
            }

        client.publish(RESPONSE_TOPIC, json.dumps(response))
    
        print(f"[MQTT] 已回复响应 -> {RESPONSE_TOPIC}: id={req_id}")

    def publish(self, topic, payload, qos=0, retain=False):
        if isinstance(payload, dict):
            payload = json.dumps(payload)
        self.client.publish(topic, payload, qos=qos, retain=retain)

    def start(self):
        """启动非阻塞循环 (使用独立线程)"""
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()

    def spin(self):
        """阻塞循环 (旧接口，兼容保留)"""
        self.client.loop_forever()