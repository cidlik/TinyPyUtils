#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Консольное приложение на curses, которое переводит двоичное число
в шестнадцатеричное.  
При запуске можно указать, сколько битов будет отображено:
    python3 bin2hex.py            # 32 бита по умолчанию
    python3 bin2hex.py --bits 48  # 48 битов

Пользователь может менять каждую ячейку мышью, нажимать «Clear» и «Exit».
"""

import argparse
import curses
import enum
import sys


class Modes(enum.Enum):
    DEFAULT = enum.auto()
    COPY = enum.auto()
    PASTE = enum.auto()


class BitToHex:
    def __init__(self, num_bits):
        self.num_bits = num_bits
        self.button_y = num_bits + 2
        self.result_y = self.button_y + 2

        self.cell_x = 5
        self.label_x = 2
        self.exit_x = 5
        self.clear_x = self.exit_x + len(" Exit ") + 2
        self.copy_x = self.clear_x + len(" Copy ") + 2
        self.paste_x = self.copy_x + len(" Paste ") + 2

        self._default_mouse_mask = curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION
        self._mode = Modes.DEFAULT
        self._value = 0
        self._paste_buffer = ""

        self._to_default_mode_btn = curses.KEY_BACKSPACE

    def _set_mode(self, mode):
        self._mode = mode
        if mode == Modes.COPY or mode == Modes.PASTE:
            curses.mousemask(0)
        else:
            curses.mousemask(self._default_mouse_mask)

    def _set_value(self, value):
        self._value = int(value, base=0)
        # try:
        #     self._value = int(value, base=0)
        # except Exception as e:
        #     stdscr.addstr(self.result_y + 2, 2, str(e))

    def _init_screen(self):
        """Инициализация экрана curses."""
        curses.curs_set(0)  # скрыть курсор
        self._stdscr.keypad(True)
        curses.mousemask(self._default_mouse_mask)
        curses.mouseinterval(0)
        self._stdscr.clear()
        self._stdscr.refresh()

    def _draw_bits(self, bits):
        """Отрисовывает вертикальный список битов."""
        for y in range(self.num_bits):
            value = bits[y]
            self._stdscr.addstr(y, self.label_x, f"{self.num_bits - 1 - y:02d}")  # номер бита
            self._stdscr.addstr(y, self.cell_x, f"[{value}]")
        self._stdscr.refresh()

    def _draw_buttons(self, highlight=None):
        """
        Отрисовывает кнопки Clear / Exit.
        highlight – 1: Exit, None – без подсветки.
        """
        paste_lbl   = " Paste "
        copy_lbl    = " Copy "
        clear_lbl   = " Clear "
        exit_lbl    = " Exit "
        normal_attr = curses.A_REVERSE
        highlight_attr = curses.A_BOLD | curses.A_STANDOUT

        self._stdscr.addstr(self.button_y, self.paste_x, paste_lbl, normal_attr)
        self._stdscr.addstr(self.button_y, self.copy_x, copy_lbl, normal_attr)
        # Clear (не подсвечиваем)
        self._stdscr.addstr(self.button_y, self.clear_x, clear_lbl, normal_attr)

        # Exit
        attr = highlight_attr if highlight == 1 else normal_attr
        self._stdscr.addstr(self.button_y, self.exit_x, exit_lbl, attr)

        self._stdscr.refresh()

    def _draw_result(self, value):
        """Показывает результат в шестнадцатеричном виде."""
        self._stdscr.move(self.result_y, 0)
        self._stdscr.clrtoeol()
        s = f"Hex: 0x{value:0{self.num_bits // 4}X}"
        if self._mode == Modes.COPY:
            s = f"{s} (copy mode)"
        elif self._mode == Modes.PASTE:
            s = f"{s} (paste mode)"
        self._stdscr.addstr(self.result_y, 2, s)
        self._stdscr.refresh()

    @staticmethod
    def toggle_bit(bits, idx):
        """Переключаем бит (0 ↔ 1)."""
        bits[idx] ^= 1

    def _get_bit_at_pos(self, y, x):
        """
        Если координаты попали в ячейку бита – возвращаем индекс бита
        (0 = верхняя ячейка = старший бит, NUM_BITS‑1 = нижняя ячейка = младший бит).
        """
        if 0 <= y < self.num_bits and self.cell_x <= x <= self.cell_x + 2:
            return y
        return None

    def _get_button_at_pos(self, y, x):
        """
        Определяем, нажата ли кнопка.
        Возвращаем 1 – Exit, 2 – Clear, None – ничего.
        """
        if y != self.button_y:
            return None
        if self.paste_x <= x < self.paste_x + len(" Paste "):
            return 4
        if self.copy_x <= x < self.copy_x + len(" Copy "):
            return 3
        if self.clear_x <= x < self.clear_x + len(" Clear "):
            return 2
        if self.exit_x <= x < self.exit_x + len(" Exit "):
            return 1
        return None

    def start(self, stdscr):
        self._stdscr = stdscr

        self._init_screen()

        # Инициализируем все биты нулями
        self._draw_bits([0] * self.num_bits)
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

                # Update result always automatically
                bits = [0] * self.num_bits
                for i in range(self.num_bits):
                    self._value |= bits[i] << (self.num_bits - 1 - i)
                self._draw_result(self._value)

                # 1) Переключаем бит только при нажатии кнопки мыши
                if bstate & (curses.BUTTON1_CLICKED | curses.BUTTON1_PRESSED):
                    bit_idx = self._get_bit_at_pos(my, mx)
                    if bit_idx is not None:
                        self.toggle_bit(bits, bit_idx)
                        # Перерисуем только изменённую строку
                        self._stdscr.addstr(
                            my, self.label_x, f"{self.num_bits - 1 - bit_idx:02d}"
                        )
                        self._stdscr.addstr(my, self.cell_x, f"[{bits[bit_idx]}]")
                        self._stdscr.refresh()
                        continue

                    btn = self._get_button_at_pos(my, mx)
                    if btn == 1:        # Exit
                        return
                    elif btn == 2:        # Clear
                        self._value = 0
                        bits = [0] * self.num_bits
                        self._draw_bits(bits)
                        self._draw_result(0)
                    elif btn == 3:
                        self._set_mode(Modes.COPY)
                        self._draw_result(self._value)
                    elif btn == 4:
                        self._set_mode(Modes.PASTE)
                        self._draw_result(0)

            elif ch in (ord('q'), 27):   # q или Esc
                break

            elif ch == self._to_default_mode_btn:
                if self._mode == Modes.PASTE:
                    self._set_value(self._paste_buffer[:-1])
                    bits = [0] * self.num_bits
                    for i, bit in enumerate(bin(self._value)[2:][::-1]):
                        bits[i] = int(bit)
                    self._draw_bits(bits[::-1])
                    self._paste_buffer = ""

                if self._mode != Modes.DEFAULT:
                    self._set_mode(Modes.DEFAULT)
                self._draw_result(self._value)


def main():
    parser = argparse.ArgumentParser(description="Перевод 0/1‑строки в hex (использует curses)")
    parser.add_argument(
        "-b",
        "--bits",
        type=int,
        default=32,
        help="количество отображаемых битов (от 1 до 128)",
    )
    args = parser.parse_args()

    if not (1 <= args.bits <= 128):
        print("Ошибка: количество битов должно быть в диапазоне 1‑128")
        return 1

    bit_to_hex = BitToHex(args.bits)
    try:
        curses.wrapper(bit_to_hex.start)
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    sys.exit(main())
