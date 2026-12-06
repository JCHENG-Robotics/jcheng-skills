"""Static boundary: no hardware, DDS, device, network or execution access."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = ("src", "scripts", "skills", "profiles", "schemas", "registry")
SUFFIXES = {".py", ".yaml", ".yml", ".sh", ".json", ".toml"}

FORBIDDEN = (
    "rclpy",
    "rospy",
    "import serial",
    "serial.Serial",
    "pyserial",
    "socketcan",
    "can0",
    "pigpio",
    "rpi.gpio",
    "/dev/",
    "cv2.VideoCapture",
    "subprocess",
    "os.system",
    "os.popen",
    "requests.get",
    "requests.post",
    "urllib.request",
    "socket.socket",
    "ExecuteMotion",
    "acquire_lease",
)


def _source_files():
    for directory in SCAN_DIRS:
        base = ROOT / directory
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and path.suffix in SUFFIXES:
                yield path


def test_no_hardware_dds_device_or_execution_tokens() -> None:
    problems = []
    for path in _source_files():
        text = path.read_text(encoding="utf-8", errors="replace").lower()
        text = text.replace("/dev/null", "")
        for token in FORBIDDEN:
            if token.lower() in text:
                problems.append(f"{path.relative_to(ROOT)}: {token}")
    assert not problems, "hardware/DDS/execution tokens found:\n" + "\n".join(problems)


def test_manifest_is_canonical_offline() -> None:
    manifest = yaml.safe_load((ROOT / "capability.yaml").read_text(encoding="utf-8"))
    assert manifest["hardware_access"] == "none"
    assert manifest["safety"]["class"] == "offline"
    assert manifest["safety"]["scopes"] == []
    assert manifest["runtime"] == {
        "ros_domains": [],
        "publishes": [],
        "subscribes": [],
    }


def test_package_has_no_runtime_modules() -> None:
    package = ROOT / "src" / "jcheng_skills"
    modules = sorted(path.name for path in package.glob("*.py"))
    assert modules == [
        "__init__.py",
        "__main__.py",
        "bindings.py",
        "capability.py",
        "cli.py",
        "consumer.py",
        "errors.py",
        "evidence.py",
        "export.py",
        "geometry.py",
        "hashing.py",
        "loader.py",
        "measurement.py",
        "model.py",
        "provider_modules.py",
        "providers.py",
        "registry.py",
        "replay.py",
        "results.py",
        "schema.py",
        "traditional.py",
        "validation.py",
    ]


def test_no_intent_or_motion_surface() -> None:
    for path in (ROOT / "src" / "jcheng_skills").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "def publish" not in text
        assert "LeaseManager" not in text
        assert "MotionCommand" not in text
        assert "TeleopCommand" not in text
