"""
Scrcpy control sender
"""

import functools
import struct
from time import sleep
from . import const


def inject(control_type: int):
    """Inject control code decorator"""
    def wrapper(f):
        @functools.wraps(f)
        def inner(*args, **kwargs):
            package = struct.pack(">B", control_type) + f(*args, **kwargs)
            if args[0].parent.control_socket is not None:
                with args[0].parent.control_socket_lock:
                    args[0].parent.control_socket.send(package)
            return package
        return inner
    return wrapper


class ControlSender:
    def __init__(self, parent):
        self.parent = parent

    @inject(const.TYPE_INJECT_KEYCODE)
    def keycode(self, keycode: int, action: int = const.ACTION_DOWN, repeat: int = 0) -> bytes:
        """Send keycode to device"""
        return struct.pack(">Biii", action, keycode, repeat, 0)

    @inject(const.TYPE_INJECT_TEXT)
    def text(self, text: str) -> bytes:
        """Send text to device"""
        buffer = text.encode("utf-8")
        return struct.pack(">i", len(buffer)) + buffer

    @inject(const.TYPE_INJECT_TOUCH_EVENT)
    def touch(self, x: int, y: int, action: int = const.ACTION_DOWN, touch_id: int = 0x1234567887654321) -> bytes:
        """Touch screen at position"""
        x, y = max(x, 0), max(y, 0)
        return struct.pack(
            ">BqiiHHHii",
            action,
            touch_id,
            int(x),
            int(y),
            int(self.parent.resolution[0]),
            int(self.parent.resolution[1]),
            0xFFFF,
            1,
            1,
        )

    @inject(const.TYPE_INJECT_SCROLL_EVENT)
    def scroll(self, x: int, y: int, h: int, v: int) -> bytes:
        """Scroll at position"""
        x, y = max(x, 0), max(y, 0)
        return struct.pack(
            ">iiHHii",
            int(x),
            int(y),
            int(self.parent.resolution[0]),
            int(self.parent.resolution[1]),
            int(h),
            int(v),
        )

    @inject(const.TYPE_BACK_OR_SCREEN_ON)
    def back_or_turn_screen_on(self, action: int = const.ACTION_DOWN) -> bytes:
        """Press back or turn screen on"""
        return struct.pack(">B", action)

    @inject(const.TYPE_SET_SCREEN_POWER_MODE)
    def set_screen_power_mode(self, mode: int = const.POWER_MODE_NORMAL) -> bytes:
        """Set screen power mode"""
        return struct.pack(">b", mode)

    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int,
              move_step_length: int = 5, move_steps_delay: float = 0.005) -> None:
        """Swipe from start to end position"""
        self.touch(start_x, start_y, const.ACTION_DOWN)
        next_x, next_y = start_x, start_y

        if end_x > self.parent.resolution[0]:
            end_x = self.parent.resolution[0]
        if end_y > self.parent.resolution[1]:
            end_y = self.parent.resolution[1]

        decrease_x = start_x > end_x
        decrease_y = start_y > end_y

        while True:
            if decrease_x:
                next_x -= move_step_length
                if next_x < end_x:
                    next_x = end_x
            else:
                next_x += move_step_length
                if next_x > end_x:
                    next_x = end_x

            if decrease_y:
                next_y -= move_step_length
                if next_y < end_y:
                    next_y = end_y
            else:
                next_y += move_step_length
                if next_y > end_y:
                    next_y = end_y

            self.touch(next_x, next_y, const.ACTION_MOVE)

            if next_x == end_x and next_y == end_y:
                self.touch(next_x, next_y, const.ACTION_UP)
                break
            sleep(move_steps_delay)

    def click(self, x: int, y: int) -> None:
        """Click at position"""
        self.touch(x, y, const.ACTION_DOWN)
        sleep(0.05)
        self.touch(x, y, const.ACTION_UP)
