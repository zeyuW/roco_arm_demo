# 终端环境加载说明（ROS2 Humble + roco_arm_demo）

## 结论
- **直接运行脚本**：不需要手动执行 `source /opt/ros/humble/setup.bash` 与 `source ~/roco_arm_demo/ros2_ws/install/setup.bash`，脚本会自行加载环境。
- **在新终端里手动敲 `ros2` 命令**：仍然需要你在该终端里 `source`，因为脚本运行在子进程，无法把环境变量“回写”到父 Shell。

## 推荐用法（无需手动 source）
- 启动整套系统：`./scripts/start_all.sh`
- 只启动驱动：`./scripts/start_ros2.sh`
- 只启动后端：`./scripts/start_backend.sh`

以上脚本都已在内部加载 ROS2 系统环境与工作空间环境。

## 为什么“脚本 source 了但新终端还是要 source”
Shell 的环境变量继承方向是：**父进程 -> 子进程**。

你运行 `./scripts/start_all.sh` 时，脚本的 `source .../setup.bash` 只对该脚本进程及其子进程生效；脚本退出后，你当前终端的环境不会被改变，所以在同一个终端里继续手敲 `ros2 ...` 仍然会提示找不到命令。

如果你希望“每个新终端一打开就自动具备 ROS2 环境”，需要把两条 `source` 放到 `~/.bashrc`（这是 Linux/ROS 的通用做法）。
