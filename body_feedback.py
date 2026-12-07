#!/usr/bin/env python3
"""Shared, read-only ROS telemetry sampling helpers."""

import argparse
import math
import time


def feedback_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--seconds', type=float, default=10, help='sampling duration (1–120 seconds)')
    return parser


def duration(parser, args):
    if not 1 <= args.seconds <= 120:
        parser.error('--seconds must be between 1 and 120')
    return args.seconds


class RangeReport:
    def __init__(self, extract):
        self.extract = extract
        self.samples = 0
        self.ranges = {}

    def receive(self, message):
        self.samples += 1
        for name, value in self.extract(message):
            if not math.isfinite(value):
                continue
            if name in self.ranges:
                low, high = self.ranges[name]
                self.ranges[name] = (min(low, value), max(high, value))
            else:
                self.ranges[name] = (value, value)

    def show(self):
        print(f'{self.samples} messages received')
        for name, (low, high) in sorted(self.ranges.items()):
            print(f'  {name}: {low:.4g} to {high:.4g} (change {high - low:.4g})')
        if not self.ranges:
            print('  No finite values received.')


def sample(node_name, seconds, topics):
    import rclpy
    from rclpy.qos import qos_profile_sensor_data

    rclpy.init()
    node = None
    try:
        node = rclpy.create_node(node_name)
        for topic, message_type, report in topics:
            node.create_subscription(message_type, topic, report.receive, qos_profile_sensor_data)
        deadline = time.monotonic() + seconds
        while (remaining := deadline - time.monotonic()) > 0:
            rclpy.spin_once(node, timeout_sec=min(remaining, 0.2))
        for topic, _, report in topics:
            print(topic)
            report.show()
        return 0 if all(getattr(report, 'samples', 0) for _, _, report in topics) else 1
    except KeyboardInterrupt:
        return 130
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


def joint_test(description, node_name, script, topic, unit, convert):
    from walk_forward import load_ros_environment
    parser = feedback_parser(description)
    seconds = duration(parser, parser.parse_args())
    load_ros_environment(script)
    from sensor_msgs.msg import JointState

    def extract(message):
        if len(message.name) != len(message.position):
            return
        for name, position in zip(message.name, message.position):
            yield f'{name} ({unit})', convert(position)

    report = RangeReport(extract)
    result = sample(node_name, seconds, [(topic, JointState, report)])
    return result if result else (0 if report.ranges else 1)
