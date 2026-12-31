from .privileged import call
from .system import device_env


def supported(env=None):
    env = device_env() if env is None else env
    return env.get("ARMADA_DEVICE_ID") == "onexsugar-sugar1"


def status():
    return call("get_sugar1_status")


def set_screen(enabled):
    return call("set_sugar1_screen", enabled=bool(enabled))


def get_rgb():
    return call("get_sugar1_rgb")


def set_rgb(config):
    return call("set_sugar1_rgb", rgb=config)


def set_fan(curve):
    return call("set_sugar1_fan", curve=str(curve))


def hardware(key, value):
    return call("sugar1_hardware", key=key, value=value)
