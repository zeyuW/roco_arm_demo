#include <rclcpp/rclcpp.hpp>
#include <arm_msgs/srv/set_enable.hpp>
#include <arm_msgs/srv/move_joint.hpp>
#include <arm_msgs/msg/robot_status.hpp> 
#include <map>
#include <functional>
#include <thread> // 用于模拟延时
#include <atomic> // 用于原子操作
#include <cctype>
#include <cmath>
#include "HR_Pro.h"
#include <rcutils/logging.h>
#include "roco_arm_driver/driver_config.hpp"

namespace roco_arm_driver {

class ArmDriverNode : public rclcpp::Node {
public:
    ArmDriverNode() : Node("arm_driver_node") {
        // 新增功能（例如新增一个“移动到指定位置”的服务/话题）时通常需要改动：
        // - arm_msgs：新增/扩展 srv 或 msg，并更新 arm_msgs 的构建文件生成接口
        // - DriverConfig：新增 xxx_service/xxx_topic/xxx_param 字段，并在 YAML 中配置，必要时用 topic_prefix 统一前缀
        // - 本文件：新增 create_service/create_publisher/create_subscription 及对应回调，并用 DriverConfig::join_name 拼接最终名称
        //
        // 通常不需要改动：
        // - main() 初始化与 spin
        // - 基础连接/析构框架（除非新增功能需要新的硬件资源生命周期管理）

        // 加载配置
        config_.load_from_node(this);

        connect_robot();

        // 创建服务，映射服务回调函数
        set_enable_srv_ = this->create_service<arm_msgs::srv::SetEnable>(
            // 话题拼接 ：前缀+服务名
            DriverConfig::join_name(config_.topic_prefix, config_.set_enable_service),
            std::bind(&ArmDriverNode::handle_set_enable, this, std::placeholders::_1, std::placeholders::_2)
        );

        move_joint_srv_ = this->create_service<arm_msgs::srv::MoveJoint>(
            DriverConfig::join_name(config_.topic_prefix, config_.move_joint_service),
            std::bind(&ArmDriverNode::handle_move_joint, this, std::placeholders::_1, std::placeholders::_2)
        );

        status_pub_ = this->create_publisher<arm_msgs::msg::RobotStatus>(
            DriverConfig::join_name(config_.topic_prefix, config_.robot_status_topic), 
            10
        );
        status_timer_ = this->create_wall_timer(
            std::chrono::milliseconds(config_.status_publish_period_ms > 0 ? config_.status_publish_period_ms : 500),
            std::bind(&ArmDriverNode::publish_status, this)
        );

        if (config_.use_simulation) {
            RCLCPP_WARN(get_logger(), "警告：当前运行在 [模拟模式]，不会连接真实硬件！");
        }
        RCLCPP_INFO(get_logger(), ">>> 驱动就绪");
    }

    ~ArmDriverNode() {
        if (!config_.use_simulation) {
            HRIF_DisConnect(config_.box_id);
        }
    }

private:
    std::string get_sdk_error(int code) {
        // HRIF_GetErrorCodeStr symbol is missing in the .so file
        return "SDK Error Code: " + std::to_string(code);
    }

    void connect_robot() {
        if (config_.use_simulation) {
            RCLCPP_INFO(get_logger(), "[模拟] 假装连接 SDK 成功");
            return;
        }

        RCLCPP_INFO(get_logger(), "正在连接机械臂 IP: %s ...", config_.controller_host.c_str());
        int ret = HRIF_Connect(config_.box_id, config_.controller_host.c_str(), static_cast<unsigned short>(config_.controller_port));
        if (ret == 0) {
            RCLCPP_INFO(get_logger(), "SDK 连接成功 (Port: %d)", config_.controller_port);
        } else {
            RCLCPP_ERROR(get_logger(), "SDK 连接失败 (Port: %d): %s", config_.controller_port, get_sdk_error(ret).c_str());
        }
    }

    // --- 业务回调 ---

    void handle_set_enable(
        const std::shared_ptr<arm_msgs::srv::SetEnable::Request> req,
        std::shared_ptr<arm_msgs::srv::SetEnable::Response> res) 
    {
        // 暂停状态查询，防止总线冲突
        pause_status_ = true;
        std::this_thread::sleep_for(std::chrono::milliseconds(100));

        if (config_.use_simulation) {
            RCLCPP_INFO(get_logger(), "[模拟] 收到 %s 指令", req->enable ? "使能" : "去使能");
            std::this_thread::sleep_for(std::chrono::milliseconds(200)); // 模拟硬件耗时
            res->success = true;
            res->message = "模拟执行成功";
            pause_status_ = false; // 恢复
            return;
        }

        // 真实逻辑
        int ret = 0;
        if (req->enable) {
            // 1. 检查是否上电
            int moving, enable, error, errCode, errAxis, breaking, pause, eStop, guard, electrify, conn, blending, inpos;
            // 尝试读取状态，如果失败则忽略，直接尝试后续操作
            HRIF_ReadRobotState(config_.box_id, config_.rbt_id, moving, enable, error, errCode, errAxis, breaking, pause, eStop, guard, electrify, conn, blending, inpos);
            
            if (electrify != 1) {
                RCLCPP_WARN(get_logger(), "检测到机械臂未上电，正在尝试上电...");
                ret = HRIF_Electrify(config_.box_id);
                if (ret != 0) {
                    std::string err_msg = get_sdk_error(ret);
                    RCLCPP_ERROR(get_logger(), "上电失败: %s", err_msg.c_str());
                    res->message = "上电失败: " + err_msg;
                    res->success = false;
                    pause_status_ = false;
                    return;
                }
                // 上电需要时间，等待3秒
                std::this_thread::sleep_for(std::chrono::seconds(3));
            }

            ret = HRIF_GrpEnable(config_.box_id, config_.rbt_id);
        } else {
            ret = HRIF_GrpDisable(config_.box_id, config_.rbt_id);
        }

        if (ret != 0) {
            std::string err_msg = get_sdk_error(ret);
            RCLCPP_ERROR(get_logger(), "使能/去使能失败: %s", err_msg.c_str());
            res->message = "执行失败: " + err_msg;
        } else {
            RCLCPP_INFO(get_logger(), "使能/去使能成功");
            res->message = "执行成功";
        }
        res->success = (ret == 0);
        
        // 恢复状态查询
        pause_status_ = false;
    }

    void handle_move_joint(
        const std::shared_ptr<arm_msgs::srv::MoveJoint::Request> req,
        std::shared_ptr<arm_msgs::srv::MoveJoint::Response> res) 
    {
        pause_status_ = true;
        std::this_thread::sleep_for(std::chrono::milliseconds(100));

        // 打印接收到的数据，验证 Python 端解析是否正确
        RCLCPP_INFO(get_logger(), "[接收数据] Speed=%.1f, Joints=[%.1f, %.1f, %.1f, %.1f, %.1f, %.1f]",
            req->speed,
            req->joints[0], req->joints[1], req->joints[2],
            req->joints[3], req->joints[4], req->joints[5]
        );

        if (config_.use_simulation) {
            RCLCPP_INFO(get_logger(), "[模拟] 正在规划并执行运动...");
            std::this_thread::sleep_for(std::chrono::milliseconds(500)); // 模拟运动耗时
            res->success = true;
            res->message = "模拟运动完成";
            pause_status_ = false;
            return;
        }

        // 真实逻辑
        int ret = HRIF_MoveJ(
            config_.box_id, config_.rbt_id, 0, 0, 0, 0, 0, 0,
            req->joints[0], req->joints[1], req->joints[2], 
            req->joints[3], req->joints[4], req->joints[5],
            config_.tcp_name, config_.ucs_name, req->speed, 50.0, 50.0, 1, 0, 0, 0, "cmd"
        );
        res->success = (ret == 0);
        res->message = (ret == 0) ? "指令已发送" : "指令拒绝";
        
        pause_status_ = false;
    }

    void publish_status() {
        if (pause_status_) return; // 如果正在执行关键指令，跳过本次查询

        auto msg = arm_msgs::msg::RobotStatus();

        if (config_.use_simulation) {
            // 模拟一些波动的数据
            double t = this->now().seconds();
            msg.joint_angles = {
                10.0 + sin(t), 20.0 + cos(t), 30.0, 0.0, 90.0, 0.0
            };
            msg.tcp_pose = {
                300.0, 100.0, 200.0, 180.0, 0.0, 0.0
            };
            msg.is_connected = true;
            msg.is_enabled = true;
            msg.is_moving = false;
            msg.error_code = 0;
        } else {
            // 真实读取 SDK
            // 1. 初始化变量 (关键修复：防止随机值)
            double j[6] = {0};
            double x=0, y=0, z=0, rx=0, ry=0, rz=0;
            int moving=0, enable=0, error=0, errCode=0, errAxis=0;
            int breaking=0, pause=0, eStop=0, guard=0, electrify=0;
            int conn=0, blending=0, inpos=0;

            // 2. 读取数据并检查返回值
            int ret_j = HRIF_ReadActJointPos(config_.box_id, config_.rbt_id, j[0], j[1], j[2], j[3], j[4], j[5]);
            int ret_t = HRIF_ReadActTcpPos(config_.box_id, config_.rbt_id, x, y, z, rx, ry, rz);
            int ret_s = HRIF_ReadRobotState(config_.box_id, config_.rbt_id, moving, enable, error, errCode, 
                                          errAxis, breaking, pause, eStop, guard, electrify, 
                                          conn, blending, inpos);
            
            // 3. 只有成功才更新
            if (ret_j == 0 && ret_t == 0 && ret_s == 0) {
                msg.joint_angles = {j[0], j[1], j[2], j[3], j[4], j[5]};
                msg.tcp_pose = {x, y, z, rx, ry, rz};
                msg.is_moving = (moving == 1);
                msg.is_enabled = (enable == 1);
                msg.is_connected = (conn == 1);
                msg.error_code = errCode;
            } else {
                // 读取失败处理
                static rclcpp::Time last_log_time(0, 0, RCL_ROS_TIME);
                auto now = this->now();
                if ((now - last_log_time).seconds() > 5.0) {
                     RCLCPP_WARN(get_logger(), "SDK状态读取失败: J=%d, T=%d, S=%d", ret_j, ret_t, ret_s);
                     last_log_time = now;
                }
                msg.is_connected = false;
            }
        }

        status_pub_->publish(msg);
    }

    rclcpp::Service<arm_msgs::srv::SetEnable>::SharedPtr set_enable_srv_;
    rclcpp::Service<arm_msgs::srv::MoveJoint>::SharedPtr move_joint_srv_;
    rclcpp::Publisher<arm_msgs::msg::RobotStatus>::SharedPtr status_pub_;
    rclcpp::TimerBase::SharedPtr status_timer_;
    std::atomic<bool> pause_status_{false};

    DriverConfig config_;
};

} // namespace roco_arm_driver

int main(int argc, char **argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<roco_arm_driver::ArmDriverNode>());
    rclcpp::shutdown();
    return 0;
}
