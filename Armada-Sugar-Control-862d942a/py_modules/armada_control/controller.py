import subprocess

from .privileged import call
from .proc import clean_env

CONTROLLER_TYPE = "/usr/libexec/armada/controller-type"
DEFAULT_TYPE = "deck-uhid"
CONTROLLER_TYPES = {
    "deck-uhid": "Steam Deck",
    "xbox-series": "Xbox Series",
    "xb360": "Xbox 360",
    "ds5": "DualSense",
}


def set_controller_takeover(enabled):
    return call("set_controller_takeover", enabled=enabled)["enabled"]


def controller_settings():
    try:
        result = call("get_controller_type")
        value = str(result.get("value") or "")
        if value in CONTROLLER_TYPES:
            return {"controllerType": value, "controllerTakeover": result.get("enabled", True)}
    except Exception:
        pass
    try:
        value = subprocess.check_output((CONTROLLER_TYPE, "get"), text=True, timeout=3, env=clean_env()).strip()
    except (OSError, subprocess.SubprocessError):
        value = DEFAULT_TYPE
    return {"controllerType": value if value in CONTROLLER_TYPES else DEFAULT_TYPE, "controllerTakeover": False}


def controller_type():
    return controller_settings()["controllerType"]


def set_controller_type(value):
    if value not in CONTROLLER_TYPES:
        raise ValueError("invalid controller type")
    return str(call("set_controller_type", value=value).get("value") or controller_settings()["controllerType"])


def inputplumber_targets(env):
    raw = env.get("ARMADA_IP_TARGETS", "")
    targets = []
    for item in raw.split(","):
        item = item.strip()
        if item in CONTROLLER_TYPES and item not in targets:
            targets.append(item)
    return targets or list(CONTROLLER_TYPES)
