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

# --------------------------------------------------------------------------- #
# 1. Парсинг аргументов
# --------------------------------------------------------------------------- #
parser = argparse.ArgumentParser(
    description="Перевод 0/1‑строки в hex (использует curses)"
)
parser.add_argument(
    "--bits",
    type=int,
    default=32,
    help="количество отображаемых битов (от 1 до 128)",
)
args = parser.parse_args()

if not (1 <= args.bits <= 128):
    sys.exit("Ошибка: количество битов должно быть в диапазоне 1‑128")

NUM_BITS = args.bits

# --------------------------------------------------------------------------- #
# 2. Константы, зависящие от NUM_BITS
# --------------------------------------------------------------------------- #
CELL_X   = 5                     # X‑координата ячейки `[0]`/`[1]`
LABEL_X  = 2                     # X‑координата метки бита
CONVERT_X = 5                    # X‑координата кнопки Convert
EXIT_X     = 20                  # X‑координата кнопки Exit
CLEAR_X    = EXIT_X + len(" Exit ") + 2   # X‑координата кнопки Clear
BUTTON_Y   = NUM_BITS + 2         # Y‑координата строк с кнопками
RESULT_Y   = BUTTON_Y + 2          # Y‑координата строки с результатом

# --------------------------------------------------------------------------- #
# 3. Вспомогательные функции
# --------------------------------------------------------------------------- #
def init_screen(stdscr):
    """Инициализация экрана curses."""
    curses.curs_set(0)  # скрыть курсор
    stdscr.keypad(True)
    curses.mousemask(
        curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION
    )
    curses.mouseinterval(0)
    stdscr.clear()
    stdscr.refresh()


def draw_bits(stdscr, bits):
    """Отрисовывает вертикальный список битов."""
    for y in range(NUM_BITS):
        value = bits[y]
        stdscr.addstr(y, LABEL_X, f"{NUM_BITS - 1 - y:02d}")  # номер бита
        stdscr.addstr(y, CELL_X, f"[{value}]")
    stdscr.refresh()


def draw_buttons(stdscr, highlight=None):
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
    stdscr.addstr(BUTTON_Y, CONVERT_X, convert_lbl, attr)

    # Clear (не подсвечиваем)
    stdscr.addstr(BUTTON_Y, CLEAR_X, clear_lbl, normal_attr)

    # Exit
    attr = highlight_attr if highlight == 1 else normal_attr
    stdscr.addstr(BUTTON_Y, EXIT_X, exit_lbl, attr)

    stdscr.refresh()


def draw_result(stdscr, value):
    """Показывает результат в шестнадцатеричном виде."""
    stdscr.move(RESULT_Y, 0)
    stdscr.clrtoeol()
    stdscr.addstr(RESULT_Y, 2, f"Hex: 0x{value:0{NUM_BITS // 4}X}")
    stdscr.refresh()


def toggle_bit(bits, idx):
    """Переключаем бит (0 ↔ 1)."""
    bits[idx] ^= 1


def get_bit_at_pos(y, x):
    """
    Если координаты попали в ячейку бита – возвращаем индекс бита
    (0 = верхняя ячейка = старший бит, NUM_BITS‑1 = нижняя ячейка = младший бит).
    """
    if 0 <= y < NUM_BITS and CELL_X <= x <= CELL_X + 2:
        return y
    return None


def get_button_at_pos(y, x):
    """
    Определяем, нажата ли кнопка.
    Возвращаем 0 – Convert, 1 – Exit, 2 – Clear, None – ничего.
    """
    if y != BUTTON_Y:
        return None
    if CONVERT_X <= x < CONVERT_X + len(" Convert "):
        return 0
    if CLEAR_X <= x < CLEAR_X + len(" Clear "):
        return 2
    if EXIT_X <= x < EXIT_X + len(" Exit "):
        return 1
    return None


# --------------------------------------------------------------------------- #
# 4. Основной цикл
# --------------------------------------------------------------------------- #
def _main(stdscr):
    init_screen(stdscr)

    # Инициализируем все биты нулями
    bits = [0] * NUM_BITS

    draw_bits(stdscr, bits)
    draw_buttons(stdscr)
    draw_result(stdscr, 0)

    while True:
        ch = stdscr.getch()
        if ch == curses.KEY_MOUSE:
            try:
                _, mx, my, _, bstate = curses.getmouse()
            except curses.error:
                continue

            # 1) Переключаем бит только при нажатии кнопки мыши
            if bstate & (curses.BUTTON1_CLICKED | curses.BUTTON1_PRESSED):
                bit_idx = get_bit_at_pos(my, mx)
                if bit_idx is not None:
                    toggle_bit(bits, bit_idx)
                    # Перерисуем только изменённую строку
                    stdscr.addstr(
                        my, LABEL_X, f"{NUM_BITS - 1 - bit_idx:02d}"
                    )
                    stdscr.addstr(my, CELL_X, f"[{bits[bit_idx]}]")
                    stdscr.refresh()
                    continue

                # 2) Клик по кнопке
                btn = get_button_at_pos(my, mx)
                if btn == 0:          # Convert
                    value = 0
                    for i in range(NUM_BITS):
                        value |= bits[i] << (NUM_BITS - 1 - i)
                    draw_result(stdscr, value)
                elif btn == 1:        # Exit
                    break
                elif btn == 2:        # Clear
                    bits = [0] * NUM_BITS
                    draw_bits(stdscr, bits)
                    draw_result(stdscr, 0)

        elif ch in (ord('q'), 27):   # q или Esc
            break


def main():
    try:
        curses.wrapper(_main)
    except KeyboardInterrupt:
        sys.exit(0)


# --------------------------------------------------------------------------- #
# 5. Точка входа
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    main()
