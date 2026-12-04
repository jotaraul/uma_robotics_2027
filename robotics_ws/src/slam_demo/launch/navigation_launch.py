import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetLaunchConfiguration, IncludeLaunchDescription, SetEnvironmentVariable, OpaqueFunction, GroupAction, EmitEvent, RegisterEventHandler, LogInfo
from launch.events import matches_action
from launch_ros.events.lifecycle import ChangeState
from launch_ros.event_handlers import OnStateTransition
from lifecycle_msgs.msg import Transition
from launch.launch_description_sources import FrontendLaunchDescriptionSource, PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node, LifecycleNode
from ament_index_python.packages import get_package_share_directory
from launch.frontend.parse_substitution import parse_substitution
from launch_ros.parameter_descriptions import ParameterFile
from ros2launch.api import get_share_file_path_from_package

# ===========================


def launch_arguments():
    return [
        DeclareLaunchArgument("params_file", default_value="params.yaml"),
    ]
# ==========================


def launch_setup(context, *args, **kwargs):

    configured_params = ParameterFile(
        get_share_file_path_from_package(
            package_name="slam_demo", file_name=LaunchConfiguration("params_file").perform(context))
    )

    # In ROS2 Jazzy, slam_toolbox is a lifecycle node: it starts "unconfigured"
    # and does nothing until it is configured and activated, which we do below.
    slam_toolbox_node = LifecycleNode(
        namespace='',
        parameters=[configured_params, {'use_lifecycle_manager': False}],
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        prefix="xterm -hold -e",
    )

    configure_event = EmitEvent(
        event=ChangeState(
            lifecycle_node_matcher=matches_action(slam_toolbox_node),
            transition_id=Transition.TRANSITION_CONFIGURE,
        )
    )

    activate_event = RegisterEventHandler(
        OnStateTransition(
            target_lifecycle_node=slam_toolbox_node,
            start_state="configuring",
            goal_state="inactive",
            entities=[
                LogInfo(msg="[slam_demo] Activating slam_toolbox."),
                EmitEvent(event=ChangeState(
                    lifecycle_node_matcher=matches_action(slam_toolbox_node),
                    transition_id=Transition.TRANSITION_ACTIVATE,
                )),
            ],
        )
    )

    slam = [slam_toolbox_node, configure_event, activate_event]

    nodes = []
    nodes.extend(slam)

    return nodes


def generate_launch_description():

    launch_description = [
        # Set env var to print messages to stdout immediately
        SetEnvironmentVariable("RCUTILS_LOGGING_BUFFERED_STREAM", "1"),
        SetEnvironmentVariable("RCUTILS_COLORIZED_OUTPUT", "1"),
    ]

    launch_description.extend(launch_arguments())
    launch_description.append(OpaqueFunction(function=launch_setup))

    return LaunchDescription(launch_description)
