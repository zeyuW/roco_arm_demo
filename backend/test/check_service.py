import rclpy
from rclpy.node import Node
from arm_msgs.srv import SetEnable, MoveJoint

def main():
    rclpy.init()
    node = Node('check_service_node')
    
    cli_enable = node.create_client(SetEnable, 'set_enable')
    cli_move = node.create_client(MoveJoint, 'move_joint')
    
    print("Waiting for /set_enable...")
    if cli_enable.wait_for_service(timeout_sec=2.0):
        print("/set_enable found!")
    else:
        print("/set_enable NOT found!")
        
    print("Waiting for /move_joint...")
    if cli_move.wait_for_service(timeout_sec=2.0):
        print("/move_joint found!")
    else:
        print("/move_joint NOT found!")
        
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
