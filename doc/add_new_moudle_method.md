遵循 **“定义 -> 实现 -> 配置”** 的 **三步走** 流程。

假设我们要新增一个 **“控制夹爪 (Control Gripper)”** 的功能。

---

### 第一层：定义数据结构 (`ros2_ws/src/arm_msgs`)

首先，你要明确后端和驱动之间传输什么数据。

1.  **新建服务定义文件**：
    在 `ros2_ws/src/arm_msgs/srv/` 下新建 `GripperCmd.srv`：
    ```text
    bool open         # true=张开, false=闭合
    float64 force     # 夹持力度 (0.0 ~ 100.0)
    ---
    bool success
    string message
    ```

2.  **注册构建配置**：
    修改 `ros2_ws/src/arm_msgs/CMakeLists.txt`：
    ```cmake
    rosidl_generate_interfaces(${PROJECT_NAME}
      "srv/SetEnable.srv"
      "srv/MoveJoint.srv"
      "srv/GripperCmd.srv"  # <--- 新增这一行
      DEPENDENCIES std_msgs
    )
    ```

3.  **编译生效**：
    ```bash
    colcon build --packages-select arm_msgs
    source install/setup.bash
    ```

---

### 第二层：实现驱动逻辑 (`ros2_ws/src/roco_arm_driver`)

告诉 C++ 收到数据后怎么操作硬件。

修改 `ros2_ws/src/roco_arm_driver/src/arm_driver_node.cpp`：

1.  **引入头文件**：
    ```cpp
    #include <arm_msgs/srv/gripper_cmd.hpp> // <--- 新增
    ```

2.  **添加回调函数** (在 `ArmDriverNode` 类中)：
    ```cpp
    // 处理夹爪逻辑
    void handle_gripper(
        const std::shared_ptr<arm_msgs::srv::GripperCmd::Request> req,
        std::shared_ptr<arm_msgs::srv::GripperCmd::Response> res) 
    {
        RCLCPP_INFO(get_logger(), "收到夹爪指令: %s, 力度=%.1f", 
                    req->open ? "张开" : "闭合", req->force);

        // 调用 SDK (假设 SDK 有这个函数)
        // int ret = HRIF_SetGripper(BOX_ID, req->open, req->force); 
        
        // 模拟成功
        int ret = 0; 
        
        res->success = (ret == 0);
        res->message = (ret == 0) ? "夹爪动作成功" : "夹爪错误";
    }
    ```

3.  **注册服务** (在构造函数中)：
    ```cpp
    // 声明成员变量
    // rclcpp::Service<arm_msgs::srv::GripperCmd>::SharedPtr gripper_srv_; 

    // 在构造函数里创建服务
    gripper_srv_ = this->create_service<arm_msgs::srv::GripperCmd>(
        "gripper_cmd", // 服务名
        std::bind(&ArmDriverNode::handle_gripper, this, _1, _2)
    );
    ```

4.  **编译驱动**：
    ```bash
    colcon build --packages-select roco_arm_driver
    ```

---

### 第三层：配置业务映射 (`backend/config`)

这是最轻松的一步。**你不需要写任何 Python 代码**，只需要告诉后端如何把 MQTT 映射到刚才写的 ROS 服务。

修改 `backend/config/services.yaml`：

```yaml
# 新增模块：控制夹爪
control_gripper:
  srv_name: "gripper_cmd"                # 对应 C++ create_service 的名字
  srv_type: "arm_msgs/srv/GripperCmd"    # 对应 .srv 文件名
  defaults:
    force: 50.0                          # 设置默认力度 (前端不传就用这个)
```

---

### 第四步：测试验证

直接通过 MQTT 发送指令即可：

```bash
# 前端发送
mosquitto_pub -t "roco_arm/rpc/request" -m '{
    "id": "grip_01", 
    "method": "control_gripper", 
    "params": { "open": true } 
}'
```

**发生了什么？**
1.  Python 后端收到 `control_gripper`。
2.  查 YAML，发现需要 `GripperCmd`。
3.  自动填充 `req.open = true` (来自 MQTT)，`req.force = 50.0` (来自 YAML 默认值)。
4.  发送给 C++，C++ 执行硬件操作。

### 总结：你需要改的文件清单

| 步骤 | 文件位置 | 作用 | 难度 |
| :--- | :--- | :--- | :--- |
| **1. 定义** | `arm_msgs/srv/Xxx.srv` <br> `arm_msgs/CMakeLists.txt` | 定义接口格式 | ⭐ |
| **2. 实现** | `roco_arm_driver/src/arm_driver_node.cpp` | 调用厂家 SDK | ⭐⭐ |
| **3. 配置** | `backend/config/services.yaml` | 暴露给前端 | ⭐ |
| **4. 代码** | **无需修改 Python 代码** | 业务逻辑层自动适配 | 🚀 |

这就是**“配置驱动架构”**的威力。增加新功能变成了一种标准化的填空题。