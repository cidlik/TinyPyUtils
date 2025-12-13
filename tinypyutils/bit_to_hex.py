#!/usr/bin/env python3

import argparse
import curses
import enum
import sys


class Modes(enum.Enum):
    DEFAULT = enum.auto()
    COPY = enum.auto()
    PASTE = enum.auto()


class Buttons(enum.Enum):
    EXIT = enum.auto()
    CLEAR = enum.auto()
    COPY = enum.auto()
    PASTE = enum.auto()

    @property
    def label(self):
        return f" {str(self.name).lower().capitalize()} "


class App:
    def __init__(self, num_bits):
        self._num_bits = num_bits
        self._button_y = num_bits + 2
        self._result_y = self._button_y + 2
        self._log_y = self._result_y + 2

        self._cell_x = 5
        self._label_x = 2
        self._exit_x = 5
        self._clear_x = self._exit_x + len(Buttons.EXIT.label) + 2
        self._copy_x = self._clear_x + len(Buttons.CLEAR.label) + 2
        self._paste_x = self._copy_x + len(Buttons.COPY.label) + 2

        self._default_mouse_mask = curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION
        self._mode = Modes.DEFAULT
        self._paste_buffer = self._empty_paste_buffer
        self._bits_buffer = self._zero_bits
        self._log_msg_len = 0

        self._to_default_mode_btn = curses.KEY_BACKSPACE

    @property
    def _empty_paste_buffer(self):
        return ""

    @property
    def _zero_bits(self):
        return [0] * self._num_bits

    @property
    def _bits_to_value(self):
        value = 0
        for i in range(self._num_bits):
            value |= self._bits_buffer[i] << (self._num_bits - 1 - i)
        return value

    @property
    def _parsed_pasted_value(self):
        if self._paste_buffer == self._empty_paste_buffer:
            return 0
        try:
            return int(self._paste_buffer[:-1], base=0)
        except ValueError as e:
            self._log(str(e))
            return 0

    def _log(self, msg):
        self._log_msg_len = len(msg)
        self._stdscr.addstr(self._log_y, self._cell_x, msg)

    def _reset_log(self):
        self._stdscr.addstr(self._log_y, self._cell_x, " " * self._log_msg_len)

    def _set_mode(self, mode):
        self._mode = mode
        if mode == Modes.COPY or mode == Modes.PASTE:
            curses.mousemask(0)
        else:
            curses.mousemask(self._default_mouse_mask)

    def _init_screen(self):
        curses.curs_set(0)  # hide the cursor
        self._stdscr.keypad(True)
        curses.mousemask(self._default_mouse_mask)
        curses.mouseinterval(0)
        self._stdscr.clear()
        self._stdscr.refresh()

    def _draw_bits(self, bits):
        for y in range(self._num_bits):
            value = bits[y]
            self._stdscr.addstr(y, self._label_x, f"{self._num_bits - 1 - y:02d}")
            self._stdscr.addstr(y, self._cell_x, f"[{value}]")
        self._stdscr.refresh()

    def _draw_buttons(self, highlight=None):
        normal_attr = curses.A_REVERSE
        highlight_attr = curses.A_BOLD | curses.A_STANDOUT

        self._stdscr.addstr(self._button_y, self._paste_x, Buttons.PASTE.label, normal_attr)
        self._stdscr.addstr(self._button_y, self._copy_x, Buttons.COPY.label, normal_attr)
        self._stdscr.addstr(self._button_y, self._clear_x, Buttons.CLEAR.label, normal_attr)

        attr = highlight_attr if highlight == 1 else normal_attr
        self._stdscr.addstr(self._button_y, self._exit_x, Buttons.EXIT.label, attr)

        self._stdscr.refresh()

    def _draw_result(self, value):
        self._stdscr.move(self._result_y, 0)
        self._stdscr.clrtoeol()

        s = f"Hex: 0x{value:0{self._num_bits // 4}X} = {value}d"
        if self._mode == Modes.COPY:
            s = f"{s} (copy mode)"
        elif self._mode == Modes.PASTE:
            s = f"{s} (paste mode)"

        self._stdscr.addstr(self._result_y, 2, s)
        self._stdscr.refresh()

    def _get_bit_at_pos(self, y, x):
        if 0 <= y < self._num_bits and self._cell_x <= x <= self._cell_x + 2:
            return y
        return None

    def _get_button_at_pos(self, y, x):
        if y != self._button_y:
            return None
        if self._paste_x <= x < self._paste_x + len(Buttons.PASTE.label):
            return Buttons.PASTE
        if self._copy_x <= x < self._copy_x + len(Buttons.COPY.label):
            return Buttons.COPY
        if self._clear_x <= x < self._clear_x + len(Buttons.CLEAR.label):
            return Buttons.CLEAR
        if self._exit_x <= x < self._exit_x + len(Buttons.EXIT.label):
            return Buttons.EXIT
        return None

    @staticmethod
    def toggle_bit(bits, idx):
        bits[idx] ^= 1

    def start(self, stdscr):
        self._stdscr = stdscr

        self._init_screen()
        self._draw_bits(self._zero_bits)
        self._draw_buttons()
        self._draw_result(0)

        while True:
            ch = self._stdscr.getch()
            if self._mode == Modes.PASTE:
                if ch == 409:
                    continue
                self._paste_buffer += chr(ch)

            if ch == curses.KEY_MOUSE:
                try:
                    _, mx, my, _, bstate = curses.getmouse()
                except curses.error:
                    continue

                self._draw_result(self._bits_to_value)

                if bstate & (curses.BUTTON1_CLICKED | curses.BUTTON1_PRESSED):
                    self._reset_log()

                    bit_idx = self._get_bit_at_pos(my, mx)
                    if bit_idx is not None:
                        self.toggle_bit(self._bits_buffer, bit_idx)
                        self._stdscr.addstr(
                            my, self._label_x, f"{self._num_bits - 1 - bit_idx:02d}"
                        )
                        self._stdscr.addstr(my, self._cell_x, f"[{self._bits_buffer[bit_idx]}]")
                        self._stdscr.refresh()
                        continue

                    btn = self._get_button_at_pos(my, mx)
                    if btn == Buttons.EXIT:
                        return
                    elif btn == Buttons.CLEAR:
                        self._bits_buffer = self._zero_bits
                        self._draw_bits(self._bits_buffer)
                        self._draw_result(0)
                    elif btn == Buttons.COPY:
                        self._set_mode(Modes.COPY)
                        self._draw_result(self._bits_to_value)
                    elif btn == Buttons.PASTE:
                        self._set_mode(Modes.PASTE)
                        self._draw_bits(self._zero_bits)
                        self._draw_result(0)

            elif ch in (ord("q"), 27):   # q or Esc
                break

            elif ch == self._to_default_mode_btn:
                if self._mode == Modes.PASTE:
                    value = self._parsed_pasted_value
                    pasted_bits = self._zero_bits
                    for i, bit in enumerate(bin(value)[2:][::-1]):
                        pasted_bits[i] = int(bit)
                    pasted_bits.reverse()
                    self._draw_bits(pasted_bits)
                    self._paste_buffer = self._empty_paste_buffer
                    self._bits_buffer = pasted_bits.copy()

                if self._mode != Modes.DEFAULT:
                    self._set_mode(Modes.DEFAULT)
                self._draw_result(self._bits_to_value)


def main():
    parser = argparse.ArgumentParser(description="Convert bits to hex and reverse")
    parser.add_argument("-b", "--bits", type=int, default=32, help="bit count")
    args = parser.parse_args()

    if not (1 <= args.bits <= 128):
        print("Out of accaptable range [1: 128]")
        return 1

    try:
        curses.wrapper(App(args.bits).start)
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    sys.exit(main())
