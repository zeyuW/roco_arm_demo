#!/usr/bin/env python3
"""
MQTT 测试脚本 - 用于测试 MQTT broker 连接和消息发送
"""
import json
import paho.mqtt.client as mqtt
import time

BROKER = 'localhost'
PORT = 1883
REQUEST_TOPIC = 'roco_arm/arm_01/cmd/enable'
RESPONSE_TOPIC = 'roco_arm/arm_01/rpc/enable'

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✓ MQTT broker 连接成功！")
        print(f"✓ 正在订阅响应主题: {RESPONSE_TOPIC}")
        client.subscribe(RESPONSE_TOPIC)
    else:
        print(f"✗ MQTT broker 连接失败，错误代码: {rc}")
        print("  请确保 MQTT broker 正在运行:")
        print("  - Ubuntu/Debian: sudo systemctl start mosquitto")
        print("  - 或运行: mosquitto -v")

def on_message(client, userdata, msg):
    print(f"\n✓ 收到响应消息:")
    print(f"  主题: {msg.topic}")
    try:
        payload = json.loads(msg.payload.decode())
        print(f"  内容: {json.dumps(payload, indent=2, ensure_ascii=False)}")
    except:
        print(f"  原始内容: {msg.payload.decode()}")

def on_disconnect(client, userdata, rc):
    if rc != 0:
        print(f"✗ MQTT 连接意外断开，错误代码: {rc}")

def main():
    print("=" * 60)
    print("MQTT 连接测试工具")
    print("=" * 60)
    print(f"\n正在连接到 MQTT broker: {BROKER}:{PORT}")
    
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    
    try:
        client.connect(BROKER, PORT, 60)
        client.loop_start()
        
        # 等待连接建立
        time.sleep(1)
        
        # 发送测试消息
        print(f"\n发送测试消息到主题: {REQUEST_TOPIC}")
        test_message = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "enable",
            "params": {
                "value": True
            }
        }
        
        print(f"消息内容: {json.dumps(test_message, indent=2, ensure_ascii=False)}")
        client.publish(REQUEST_TOPIC, json.dumps(test_message))
        print("消息已发送，等待响应...")
        print("(按 Ctrl+C 退出)\n")
        
        # 保持运行以接收响应
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n正在退出...")
            client.loop_stop()
            client.disconnect()
            
    except ConnectionRefusedError:
        print("✗ 无法连接到 MQTT broker")
        print("\n请确保 MQTT broker 正在运行:")
        print("  1. 安装 mosquitto: sudo apt install mosquitto mosquitto-clients")
        print("  2. 启动服务: sudo systemctl start mosquitto")
        print("  3. 或直接运行: mosquitto -v")
    except Exception as e:
        print(f"✗ 发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
