from CPS import CPSClient
import sys

def main():
    # 初始化客户端
    cps = CPSClient()
    IP = '192.168.3.96'  # 控制器实际IP（根据现场配置修改）
    port = 10003  # 控制器默认端口

    # 1. 连接控制器
    print("=== 正在连接控制器 ===")
    connect_ret = cps.HRIF_Connect(0, IP, port)
    print(f"连接返回值（0=成功）：{connect_ret}")
    is_connected = cps.HRIF_IsConnected(0)
    print(f"连接状态：{'已连接' if is_connected else '未连接'}")
    if connect_ret != 0 or not is_connected:
        print("❌ 控制器连接失败，请检查：1. IP/端口是否正确 2. 控制器是否开机 3. 网络是否通")
        return

    # 2. 机器人上电
    print("\n=== 正在给机器人上电 ===")
    power_ret = cps.HRIF_Electrify(0)
    print(f"上电返回值（0=成功）：{power_ret}")
    if power_ret != 0:
        print("❌ 上电失败，断开连接")
        cps.HRIF_DisConnect(0)
        return

    # 3. 机器人使能
    print("\n=== 正在使能机器人 ===")
    enable_ret = cps.HRIF_GrpEnable(0, 0)
    print(f"使能返回值（0=成功）：{enable_ret}")
    if enable_ret == 0:
        print("✅ 机器人通信+上电+使能全流程成功！")
    else:
        print("❌ 使能失败，可添加状态读取查看原因：")
        # 读取机器人状态（排查错误）
        result = []
        cps.HRIF_ReadRobotState(0, 0, result)
        print(f"机器人状态：{result}")

    # 4. 可选：测试完成后断开连接
    # print("\n=== 断开连接 ===")
    # cps.HRIF_DisConnect(0)

if __name__ == "__main__":
    main()