#ifndef ROCO_ARM_DRIVER_DRIVER_CONFIG_HPP_
#define ROCO_ARM_DRIVER_DRIVER_CONFIG_HPP_

#include <string>
#include <rclcpp/rclcpp.hpp>

namespace roco_arm_driver {

struct DriverConfig {
    // 新增能力（新增 topic/service 或新的可配置项）时通常需要改动：
    // - 在此结构体里新增字段（例如 xxx_topic / xxx_service / xxx_limit 等）
    // - 在 driver_config.cpp 的 load_from_node() 里新增 declare_parameter/get_parameter
    // - 在 roco_arm_driver/config/*.yaml 中新增对应 ros__parameters 项（用不同 YAML 切换不同运行模式/设备参数）
    //


    // Parameters
    std::string log_level;
    std::string topic_prefix;
    std::string controller_host;
    int controller_port;
    unsigned int box_id;
    unsigned int rbt_id;
    bool use_simulation;
    int status_publish_period_ms;
    std::string robot_status_topic;
    std::string set_enable_service;
    std::string move_joint_service;
    std::string tcp_name;
    std::string ucs_name;
    std::string move_joint_speed_unit;
    bool move_joint_apply_override;
    double move_joint_max_velocity_deg_s;
    double move_joint_max_acc_deg_s2;
    double move_joint_radius_mm;

    // Load parameters from node
    void load_from_node(rclcpp::Node* node);

    // Apply log level to the node's logger
    void apply_log_level(rclcpp::Node* node);

    // Helper to join topic/service names with prefix
    static std::string join_name(const std::string& prefix, const std::string& name);
};

} // namespace roco_arm_driver

#endif // ROCO_ARM_DRIVER_DRIVER_CONFIG_HPP_
