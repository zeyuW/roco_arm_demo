#include <rclcpp/rclcpp.hpp>
#include <arm_msgs/srv/set_enable.hpp>
#include <arm_msgs/srv/move_joint.hpp>
#include <map>
#include <functional>
#include <thread> // 用于模拟延时
#include "HR_Pro.h"

// ==========================================
// [核心设置] 模拟模式开关
// true  = 开启模拟 (无硬件开发模式)
// false = 关闭模拟 (上机真实模式)
// ==========================================
#define USE_SIMULATION true 
// ==========================================

#define ROBOT_IP "192.168.0.10"
#define BOX_ID 0
#define RBT_ID 0

class ArmDriverNode : public rclcpp::Node {
public:
    ArmDriverNode() : Node("arm_driver_node") {
        connect_robot();

        set_enable_srv_ = this->create_service<arm_msgs::srv::SetEnable>(
            "set_enable",
            std::bind(&ArmDriverNode::handle_set_enable, this, std::placeholders::_1, std::placeholders::_2)
        );

        move_joint_srv_ = this->create_service<arm_msgs::srv::MoveJoint>(
            "move_joint",
            std::bind(&ArmDriverNode::handle_move_joint, this, std::placeholders::_1, std::placeholders::_2)
        );

        if (USE_SIMULATION) {
            RCLCPP_WARN(get_logger(), "⚠️  警告：当前运行在 [模拟模式]，不会连接真实硬件！");
        }
        RCLCPP_INFO(get_logger(), ">>> 驱动就绪");
    }

    ~ArmDriverNode() {
        if (!USE_SIMULATION) {
            HRIF_DisConnect(BOX_ID);
        }
    }

private:
    void connect_robot() {
        if (USE_SIMULATION) {
            RCLCPP_INFO(get_logger(), "✅ [模拟] 假装连接 SDK 成功");
            return;
        }

        RCLCPP_INFO(get_logger(), "正在连接机械臂 IP: %s ...", ROBOT_IP);
        int ret = HRIF_Connect(BOX_ID, ROBOT_IP, 10003);
        if (ret == 0) RCLCPP_INFO(get_logger(), "✅ SDK 连接成功");
        else RCLCPP_ERROR(get_logger(), "❌ SDK 连接失败: %d", ret);
    }

    // --- 业务回调 ---

    void handle_set_enable(
        const std::shared_ptr<arm_msgs::srv::SetEnable::Request> req,
        std::shared_ptr<arm_msgs::srv::SetEnable::Response> res) 
    {
        if (USE_SIMULATION) {
            RCLCPP_INFO(get_logger(), "[模拟] 收到 %s 指令", req->enable ? "使能" : "去使能");
            std::this_thread::sleep_for(std::chrono::milliseconds(200)); // 模拟硬件耗时
            res->success = true;
            res->message = "模拟执行成功";
            return;
        }

        // 真实逻辑
        int ret = req->enable ? HRIF_GrpEnable(BOX_ID, RBT_ID) : HRIF_GrpDisable(BOX_ID, RBT_ID);
        res->success = (ret == 0);
        res->message = (ret == 0) ? "执行成功" : "执行失败";
    }

    void handle_move_joint(
        const std::shared_ptr<arm_msgs::srv::MoveJoint::Request> req,
        std::shared_ptr<arm_msgs::srv::MoveJoint::Response> res) 
    {
        // 打印接收到的数据，验证 Python 端解析是否正确
        RCLCPP_INFO(get_logger(), "[接收数据] Speed=%.1f, Joints=[%.1f, %.1f, %.1f, %.1f, %.1f, %.1f]",
            req->speed,
            req->joints[0], req->joints[1], req->joints[2],
            req->joints[3], req->joints[4], req->joints[5]
        );

        if (USE_SIMULATION) {
            RCLCPP_INFO(get_logger(), "[模拟] 正在规划并执行运动...");
            std::this_thread::sleep_for(std::chrono::milliseconds(500)); // 模拟运动耗时
            res->success = true;
            res->message = "模拟运动完成";
            return;
        }

        // 真实逻辑
        int ret = HRIF_MoveJ(
            BOX_ID, RBT_ID, 0, 0, 0, 0, 0, 0,
            req->joints[0], req->joints[1], req->joints[2], 
            req->joints[3], req->joints[4], req->joints[5],
            "TCP", "Base", req->speed, 50.0, 50.0, 1, 0, 0, 0, "cmd"
        );
        res->success = (ret == 0);
        res->message = (ret == 0) ? "指令已发送" : "指令拒绝";
    }

    rclcpp::Service<arm_msgs::srv::SetEnable>::SharedPtr set_enable_srv_;
    rclcpp::Service<arm_msgs::srv::MoveJoint>::SharedPtr move_joint_srv_;
};

int main(int argc, char **argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<ArmDriverNode>());
    rclcpp::shutdown();
    return 0;
}