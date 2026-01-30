#include "roco_arm_driver/driver_config.hpp"
#include <rcutils/logging.h>

namespace roco_arm_driver {

void DriverConfig::load_from_node(rclcpp::Node* node) {
    // Declare parameters with default values
    // 新增参数时通常需要改动：
    // - 在这里 declare_parameter("xxx", 默认值)
    // - 在下方 Get parameters 里 get_parameter("xxx") 并赋值到 DriverConfig 成员
    // - 在 roco_arm_driver/config/*.yaml 的 ros__parameters 增加同名键以覆盖默认值
    //
    // 通常不需要改动：
    // - 这些“默认值”本身（生产/仿真建议通过不同 YAML 覆盖，而不是改代码）
    node->declare_parameter<std::string>("log_level", "INFO");
    node->declare_parameter<std::string>("topic_prefix", "/roco_arm");
    node->declare_parameter<std::string>("arm_controller_host", "192.168.0.10");
    node->declare_parameter<int>("arm_controller_port", 10003);
    node->declare_parameter<int>("box_id", 0);
    node->declare_parameter<int>("rbt_id", 0);
    // Use simulation default false, but allow override
    node->declare_parameter<bool>("use_simulation", false);
    node->declare_parameter<int>("status_publish_period_ms", 500);
    node->declare_parameter<std::string>("robot_status_topic", "robot_status");
    node->declare_parameter<std::string>("set_enable_service", "set_enable");
    node->declare_parameter<std::string>("move_joint_service", "move_joint");
    node->declare_parameter<std::string>("tcp_name", "TCP");
    node->declare_parameter<std::string>("ucs_name", "Base");
    node->declare_parameter<std::string>("move_joint_speed_unit", "percent");
    node->declare_parameter<bool>("move_joint_apply_override", true);
    node->declare_parameter<double>("move_joint_max_velocity_deg_s", 200.0);
    node->declare_parameter<double>("move_joint_max_acc_deg_s2", 500.0);
    node->declare_parameter<double>("move_joint_radius_mm", 0.0);

    // Get parameters
    log_level = node->get_parameter("log_level").as_string();
    topic_prefix = node->get_parameter("topic_prefix").as_string();
    controller_host = node->get_parameter("arm_controller_host").as_string();
    controller_port = node->get_parameter("arm_controller_port").as_int();
    box_id = static_cast<unsigned int>(node->get_parameter("box_id").as_int());
    rbt_id = static_cast<unsigned int>(node->get_parameter("rbt_id").as_int());
    use_simulation = node->get_parameter("use_simulation").as_bool();
    status_publish_period_ms = node->get_parameter("status_publish_period_ms").as_int();
    robot_status_topic = node->get_parameter("robot_status_topic").as_string();
    set_enable_service = node->get_parameter("set_enable_service").as_string();
    move_joint_service = node->get_parameter("move_joint_service").as_string();
    tcp_name = node->get_parameter("tcp_name").as_string();
    ucs_name = node->get_parameter("ucs_name").as_string();
    move_joint_speed_unit = node->get_parameter("move_joint_speed_unit").as_string();
    move_joint_apply_override = node->get_parameter("move_joint_apply_override").as_bool();
    move_joint_max_velocity_deg_s = node->get_parameter("move_joint_max_velocity_deg_s").as_double();
    move_joint_max_acc_deg_s2 = node->get_parameter("move_joint_max_acc_deg_s2").as_double();
    move_joint_radius_mm = node->get_parameter("move_joint_radius_mm").as_double();

    // Apply log level immediately after loading
    apply_log_level(node);
}

void DriverConfig::apply_log_level(rclcpp::Node* node) {
    std::string level = log_level;
    for (auto &c : level) c = static_cast<char>(::toupper(static_cast<unsigned char>(c)));

    int sev = RCUTILS_LOG_SEVERITY_INFO;
    if (level == "DEBUG") sev = RCUTILS_LOG_SEVERITY_DEBUG;
    else if (level == "INFO") sev = RCUTILS_LOG_SEVERITY_INFO;
    else if (level == "WARN" || level == "WARNING") sev = RCUTILS_LOG_SEVERITY_WARN;
    else if (level == "ERROR") sev = RCUTILS_LOG_SEVERITY_ERROR;
    else if (level == "FATAL") sev = RCUTILS_LOG_SEVERITY_FATAL;
    
    rcutils_ret_t rc = rcutils_logging_set_logger_level(node->get_logger().get_name(), sev);
    if (rc != RCUTILS_RET_OK) {
        RCLCPP_WARN(node->get_logger(), "设置日志级别失败: %d", static_cast<int>(rc));
    }
}

std::string DriverConfig::join_name(const std::string& prefix, const std::string& name) {
    if (prefix.empty()) {
        if (!name.empty() && name.front() == '/') return name;
        return name;
    }
    std::string p = prefix;
    if (!p.empty() && p.front() != '/') p = "/" + p;
    while (p.size() > 1 && p.back() == '/') p.pop_back();

    std::string n = name;
    while (!n.empty() && n.front() == '/') n.erase(n.begin());
    if (n.empty()) return p;
    return p + "/" + n;
}

} // namespace roco_arm_driver
