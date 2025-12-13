#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Консольное приложение на curses, которое переводит двоичное число
в шестнадцатеричное.  
При запуске можно указать, сколько битов будет отображено:
    python3 bin2hex.py            # 32 бита по умолчанию
    python3 bin2hex.py --bits 48  # 48 битов

Пользователь может менять каждую ячейку мышью, нажимать
«Convert», «Clear» и «Exit».
"""

import argparse
import curses
import sys


class BitToHex:
    def __init__(self, num_bits):
        self.num_bits = num_bits
        self.button_y = num_bits + 2
        self.result_y = self.button_y + 2

        self.cell_x = 5
        self.label_x = 2
        self.convert_x = 5
        self.exit_x = 20
        self.clear_x = self.exit_x + len(" Exit ") + 2

        self._stdscr = None

    def _init_screen(self):
        """Инициализация экрана curses."""
        curses.curs_set(0)  # скрыть курсор
        self._stdscr.keypad(True)
        curses.mousemask(
            curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION
        )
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
        Отрисовывает кнопки Convert / Clear / Exit.
        highlight – 0: Convert, 1: Exit, None – без подсветки.
        """
        convert_lbl = " Convert "
        clear_lbl   = " Clear "
        exit_lbl    = " Exit "
        normal_attr = curses.A_REVERSE
        highlight_attr = curses.A_BOLD | curses.A_STANDOUT

        # Convert
        attr = highlight_attr if highlight == 0 else normal_attr
        self._stdscr.addstr(self.button_y, self.convert_x, convert_lbl, attr)

        # Clear (не подсвечиваем)
        self._stdscr.addstr(self.button_y, self.clear_x, clear_lbl, normal_attr)

        # Exit
        attr = highlight_attr if highlight == 1 else normal_attr
        self._stdscr.addstr(self.button_y, self.exit_x, exit_lbl, attr)

        self._stdscr.refresh()

    def draw_result(self, value):
        """Показывает результат в шестнадцатеричном виде."""
        self._stdscr.move(self.result_y, 0)
        self._stdscr.clrtoeol()
        self._stdscr.addstr(self.result_y, 2, f"Hex: 0x{value:0{self.num_bits // 4}X}")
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
        Возвращаем 0 – Convert, 1 – Exit, 2 – Clear, None – ничего.
        """
        if y != self.button_y:
            return None
        if self.convert_x <= x < self.convert_x + len(" Convert "):
            return 0
        if self.clear_x <= x < self.clear_x + len(" Clear "):
            return 2
        if self.exit_x <= x < self.exit_x + len(" Exit "):
            return 1
        return None

    def start(self, stdscr):
        self._stdscr = stdscr

        self._init_screen()

        # Инициализируем все биты нулями
        bits = [0] * self.num_bits

        self._draw_bits(bits)
        self._draw_buttons()
        self.draw_result(0)

        while True:
            ch = self._stdscr.getch()
            if ch == curses.KEY_MOUSE:
                try:
                    _, mx, my, _, bstate = curses.getmouse()
                except curses.error:
                    continue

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

                    # 2) Клик по кнопке
                    btn = self._get_button_at_pos(my, mx)
                    if btn == 0:          # Convert
                        value = 0
                        for i in range(self.num_bits):
                            value |= bits[i] << (self.num_bits - 1 - i)
                        self.draw_result(value)
                    elif btn == 1:        # Exit
                        break
                    elif btn == 2:        # Clear
                        bits = [0] * self.num_bits
                        self._draw_bits(bits)
                        self.draw_result(0)

            elif ch in (ord('q'), 27):   # q или Esc
                break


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
