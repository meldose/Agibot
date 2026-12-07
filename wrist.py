#!/usr/bin/env python3
"""Preview the current wrist position and a proposed adjustment."""

import argparse
import math


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('side', choices=('left', 'right'))
    parser.add_argument('axis', choices=('roll', 'pitch', 'yaw'))
    parser.add_argument('--delta-deg', type=float, default=1.0)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    if not 0 < abs(args.delta_deg) <= 10:
        parser.error('--delta-deg must be nonzero and at most 10 degrees')
    if args.execute:
        parser.exit(1, 'Wrist execution is unavailable: the original joint controller and verified wrist limits are missing.\n')
    from robot import Robot
    robot = Robot()
    try:
        joints = robot.get_jointstate()
        name = f'{args.side}_wrist_{args.axis}_joint'
        position = joints[name]['position']
        if not math.isfinite(position):
            parser.exit(1, 'Invalid wrist feedback.\n')
        print(f'{name}: {position:.5f} -> {position + math.radians(args.delta_deg):.5f} rad')
        print('Preview only; target limits have not been verified. No command sent.')
    finally:
        robot.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
