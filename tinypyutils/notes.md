# Кнопки их их значения

```python
import curses

for member in curses.__dict__:
    if not str(member).startswith("BUTTON"):
        continue
    spaces = 40 - len(member)
    print(f"{member}{spaces * " "}{hex(getattr(curses, member))}")
```

```
BUTTON1_PRESSED                         0x2
BUTTON1_RELEASED                        0x1
BUTTON1_CLICKED                         0x4
BUTTON1_DOUBLE_CLICKED                  0x8
BUTTON1_TRIPLE_CLICKED                  0x10
BUTTON2_PRESSED                         0x40
BUTTON2_RELEASED                        0x20
BUTTON2_CLICKED                         0x80
BUTTON2_DOUBLE_CLICKED                  0x100
BUTTON2_TRIPLE_CLICKED                  0x200
BUTTON3_PRESSED                         0x800
BUTTON3_RELEASED                        0x400
BUTTON3_CLICKED                         0x1000
BUTTON3_DOUBLE_CLICKED                  0x2000
BUTTON3_TRIPLE_CLICKED                  0x4000
BUTTON4_PRESSED                         0x10000
BUTTON4_RELEASED                        0x8000
BUTTON4_CLICKED                         0x20000
BUTTON4_DOUBLE_CLICKED                  0x40000
BUTTON4_TRIPLE_CLICKED                  0x80000
BUTTON5_PRESSED                         0x200000
BUTTON5_RELEASED                        0x100000
BUTTON5_CLICKED                         0x400000
BUTTON5_DOUBLE_CLICKED                  0x800000
BUTTON5_TRIPLE_CLICKED                  0x1000000
BUTTON_SHIFT                            0x4000000
BUTTON_CTRL                             0x2000000
BUTTON_ALT                              0x8000000
```
