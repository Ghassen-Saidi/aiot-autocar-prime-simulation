#!/usr/bin/env python3
"""Static repository validation for Classic, Fortress and Harmonic variants."""
import argparse
import ast
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKAGES = [
    "src/aiot_autocar_prime_sim/package.xml",
    "src/aiot_autocar_prime_sim_v3_map/package.xml",
    "src/aiot_autocar_prime_sim_v3_nav/package.xml",
]
MODELS = [
    "src/aiot_autocar_prime_sim/urdf/aiot_autocar_prime.urdf.xacro",
    "src/aiot_autocar_prime_sim_v3_map/urdf/aiot_autocar_prime.urdf.xacro",
    "src/aiot_autocar_prime_sim_v3_nav/urdf/aiot_autocar_prime.urdf.xacro",
]
WORLDS = [
    "src/aiot_autocar_prime_sim/worlds/empty.world",
    "src/aiot_autocar_prime_sim_v3_map/worlds/empty.world",
    "src/aiot_autocar_prime_sim_v3_nav/worlds/empty.world",
    "src/aiot_autocar_prime_sim_v3_nav/worlds/prime_mapping_maze.world",
]

def read(path):
    return (ROOT / path).read_text(encoding="utf-8")

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", required=True, choices=(
        "classic-humble", "fortress-humble", "harmonic-humble"))
    profile = parser.parse_args().profile

    package_roots = []
    for path in PACKAGES:
        root = ET.parse(ROOT / path).getroot()
        package_roots.append(root)
        print("[XML PASS]", path)
    for path in MODELS + WORLDS:
        ET.parse(ROOT / path)
        print("[XML PASS]", path)

    for path in ROOT.glob("src/**/launch/*.py"):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        print("[PY PASS]", path.relative_to(ROOT))
    ast.parse((ROOT / "scripts/simulation_diagnostics/live_monitor.py").read_text(
        encoding="utf-8"), filename="live_monitor.py")
    for path in (ROOT / "scripts/simulation_diagnostics").glob("*.sh"):
        subprocess.run(["bash", "-n", str(path)], check=True)
    for path in (ROOT / "scripts/simulation_diagnostics").glob("test_*.sh"):
        subprocess.run(["bash", "-n", str(path)], check=True)

    deps = [{entry.text for entry in root.findall("exec_depend")} for root in package_roots]
    models = "\n".join(read(path) for path in MODELS)
    launches = "\n".join(
        path.read_text(encoding="utf-8")
        for path in ROOT.glob("src/**/launch/gazebo.launch.py"))
    worlds = "\n".join(read(path) for path in WORLDS)

    if profile == "classic-humble":
        require(any("gazebo_ros" in dep for dep in deps), "Classic gazebo_ros dependency missing")
        require("gazebo_ros2_control/GazeboSystem" in models, "Classic GazeboSystem hardware plugin missing")
        require("libgazebo_ros_ray_sensor.so" in models, "Classic ROS LiDAR plugin missing")
        require("spawn_entity.py" in launches, "Classic spawn_entity.py launch path missing")
    else:
        for dep in deps:
            require({"ros_gz_sim", "ros_gz_bridge", "gz_ros2_control"}.issubset(dep),
                    "Gazebo Sim dependencies missing from a package.xml")
        require("gz_ros2_control/GazeboSimSystem" in models, "Gazebo Sim hardware interface missing")
        require("gz_ros2_control-system" in models, "Gazebo Sim control plugin missing")
        require("<topic>/scan</topic>" in models, "LiDAR Gazebo transport topic missing")
        require("<gz_frame_id>laser_link</gz_frame_id>" in models, "LiDAR Gazebo frame ID missing")
        for old in (
            "libgazebo_ros2_control.so", "libgazebo_ros_ray_sensor.so",
            "libgazebo_ros_camera.so", "libgazebo_ros_imu_sensor.so",
            "gazebo_ros2_control/GazeboSystem", "spawn_entity.py",
        ):
            require(old not in models + launches, "Classic-only reference remains: " + old)
        if profile == "fortress-humble":
            require("ignition.msgs.Clock" in launches, "Fortress bridge must use ignition.msgs.Clock")
            require("libignition-gazebo-sensors-system.so" in worlds, "Fortress Sensors system missing")
            require("gz-sim-sensors-system" not in worlds, "Harmonic Sensors plugin found in Fortress world")
        else:
            require("gz.msgs.Clock" in launches, "Harmonic bridge must use gz.msgs.Clock")
            require("ignition.msgs." not in launches, "Fortress transport types remain in Harmonic launch")
            require("gz-sim-sensors-system" in worlds, "Harmonic Sensors system missing")
            require("libignition-gazebo-sensors-system.so" not in worlds, "Fortress Sensors plugin found in Harmonic world")

    print("[PASS] Profile-specific checks:", profile)
    print("[PASS] XML, Python, Bash and simulator wiring checks completed")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("[FAIL]", exc, file=sys.stderr)
        sys.exit(1)
