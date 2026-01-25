#!/usr/bin/env python3
"""
MQTT 测试脚本 - 适配 VSMqtt 协议
功能：
1. 监听状态上报 (roco_arm/status)
2. 发送 RPC 请求 (roco_arm/rpc/request)
3. 接收 RPC 响应 (roco_arm/rpc/response)
"""
import json
import time
import uuid
import paho.mqtt.client as mqtt

BROKER = 'localhost'
PORT = 1883

TOPIC_REQUEST = 'roco_arm/rpc/request'
TOPIC_RESPONSE = 'roco_arm/rpc/response'
TOPIC_STATUS = 'roco_arm/status'

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"✓ MQTT 连接成功")
        client.subscribe([(TOPIC_RESPONSE, 0), (TOPIC_STATUS, 0)])
        print(f"✓ 已订阅: {TOPIC_RESPONSE}, {TOPIC_STATUS}")
    else:
        print(f"✗ 连接失败: {rc}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        if msg.topic == TOPIC_RESPONSE:
            print(f"\n[RPC 响应] ID={payload.get('id')}")
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        elif msg.topic == TOPIC_STATUS:
            ts = payload.get('ts')
            joints = payload.get('joint_angles')
            enabled = payload.get('is_enabled')
            moving = payload.get('is_moving')
            print(f"[状态] ts={ts} enabled={enabled} moving={moving} joints={joints}", end='\r')
    except Exception as e:
        print(f"\n[错误] 解析消息失败: {e}")

def send_request(client, method, params=None):
    req_id = str(uuid.uuid4())
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "id": req_id,
        "params": params or {}
    }
    print(f"\n[发送请求] {method} (ID: {req_id})")
    client.publish(TOPIC_REQUEST, json.dumps(payload))
    return req_id

def main():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    
    try:
        client.connect(BROKER, PORT, 60)
        client.loop_start()
        time.sleep(1) # 等待连接
        
        # 1. 发送使能指令
        send_request(client, "arm_enable", {})
        time.sleep(2)
        
        # 2. 发送移动指令
        send_request(client, "move_joint", {
            "joints": [10.0, 20.0, 30.0, 0.0, 90.0, 0.0],
            "speed": 50.0
        })
        time.sleep(2)
        
        # 3. 发送去使能指令
        send_request(client, "arm_disable", {})
        time.sleep(2)
        
        print("\n测试完成，正在退出...")
        client.loop_stop()
        client.disconnect()
        
    except KeyboardInterrupt:
        client.loop_stop()
        client.disconnect()
    except Exception as e:
        print(f"发生错误: {e}")

if __name__ == '__main__':
    main()
