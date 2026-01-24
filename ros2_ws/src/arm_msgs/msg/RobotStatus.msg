# 机械臂实时状态定义

# 6个关节角度 (单位: 度 或 弧度，需统一)
float64[6] joint_angles

# 末端 TCP 位姿 (X, Y, Z, Rx, Ry, Rz)
float64[6] tcp_pose

# 错误码 (对应 SDK 的错误码，0 为正常)
int32 error_code

# 状态标志位
bool is_moving      # 是否正在运动
bool is_connected   # 是否连接正常
bool is_enabled     # 是否已使能