#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ПИНГВИН: ПУТЬ ИМПЕРАТОРА
Игра для конкурса «В объективе — птица», номинация «Цифровая орнитология».

Терминальная игра. Только стандартная библиотека Python 3.6+.
Адаптивная вёрстка: игра подстраивается под размер окна терминала.
Цвета, анимация, девять испытаний, из них шесть динамических.

Автор: D.A  (c) 2026 D.A
Лицензия: CC BY-NC-SA 4.0 — см. файл LICENSE.

Запуск:   python3 penguin_game.py
Флаги:    --fast (без пауз и печатной машинки)
          --seed N (детерминированный случай)
          --no-color (без ANSI-цвета)
Тесты:    python3 -m unittest discover -s tests -v
"""

WATERMARK = "(c) 2026 D.A · CC BY-NC-SA 4.0"
VERSION = "2.0"

import argparse
import math
import os
import random
import shutil
import sys
import textwrap
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

if os.name == "nt":
    import msvcrt
    os.system("")  # ANSI-цвета в Windows 10+
    try:
        os.system("chcp 65001 >nul")
    except Exception:
        pass
else:
    import select
    import termios
    import tty

MIN_W, MIN_H = 60, 20
FAST = False
COLOR_ENABLED = True

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"


def fg(n):
    return "\x1b[38;5;%dm" % n


def bg(n):
    return "\x1b[48;5;%dm" % n


S_TITLE = BOLD + fg(195)
S_SUB = fg(117)
S_TEXT = fg(252)
S_MUTED = fg(245)
S_FAINT = fg(240)
S_ACCENT = BOLD + fg(220)
S_GOLD = fg(220)
S_GREEN = BOLD + fg(114)
S_RED = BOLD + fg(203)
S_CYAN = BOLD + fg(87)
S_PINK = BOLD + fg(213)
S_PURPLE = BOLD + fg(141)
S_WHITE = BOLD + fg(231)
S_BORDER = fg(117)
S_BORDER_DIM = fg(60)
S_ICE = BOLD + fg(195)
S_WATER = fg(39)
S_DEEP = fg(25)
S_YELLOW = BOLD + fg(226)


def _unicode_ok():
    enc = (getattr(sys.stdout, "encoding", "") or "").lower()
    return "utf" in enc


UNICODE = _unicode_ok()
UI = {}


def setup_ui():
    global UI
    if UNICODE:
        UI = {
            "tl": "╭", "tr": "╮", "bl": "╰", "br": "╯",
            "h": "─", "v": "│",
            "full": "█", "empty": "░",
            "heart": "♥", "heart0": "♡",
            "dot": "·", "star": "✦", "snow": "❄",
            "fish": "><>", "exit": "⌂",
            "vue": "▸", "rule": "─",
        }
    else:
        UI = {
            "tl": "+", "tr": "+", "bl": "+", "br": "+",
            "h": "-", "v": "|",
            "full": "#", "empty": "-",
            "heart": "<3", "heart0": "<_",
            "dot": ".", "star": "*", "snow": "*",
            "fish": "><>", "exit": "+",
            "vue": ">", "rule": "-",
        }


setup_ui()


def clamp(value, lo, hi):
    return max(lo, min(hi, value))


def wrap_text(text, width):
    width = max(1, int(width))
    if not text:
        return [""]
    return textwrap.wrap(str(text), width=width, break_long_words=True,
                         break_on_hyphens=True) or [""]


def bar_text(value, maximum=100.0, width=14):
    if width <= 0:
        return ""
    ratio = 0.0 if maximum <= 0 else clamp(float(value) / float(maximum), 0.0, 1.0)
    filled = int(round(width * ratio))
    return UI["full"] * filled + UI["empty"] * (width - filled)


def hearts_text(lives, total=3):
    lives = int(clamp(lives, 0, total))
    return UI["heart"] * lives + UI["heart0"] * (total - lives)


def paint(text, style=""):
    if COLOR_ENABLED and style:
        return style + text + RESET
    return text


def clear():
    sys.stdout.write("\x1b[2J\x1b[H")
    sys.stdout.flush()


def say(text="", style=""):
    sys.stdout.write(paint(text, style) + "\n")
    sys.stdout.flush()


def nap(sec):
    if not FAST:
        time.sleep(sec)


def slow(text="", style="", delay=0.022):
    if FAST or delay <= 0:
        say(text, style)
        return
    if COLOR_ENABLED and style:
        sys.stdout.write(style)
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write((RESET if COLOR_ENABLED and style else "") + "\n")
    sys.stdout.flush()


def flash(n=2):
    if FAST:
        return
    for _ in range(n):
        sys.stdout.write("\x1b[?5h")
        sys.stdout.flush()
        time.sleep(0.06)
        sys.stdout.write("\x1b[?5l")
        sys.stdout.flush()
        time.sleep(0.06)


def pause(prompt="  [Enter — продолжить] "):
    try:
        input(prompt)
    except EOFError:
        pass


def choose(n):
    while True:
        try:
            raw = input("  Выбор (1-%d, 0 — выход): " % n).strip().lower()
        except EOFError:
            return 1
        if raw in ("0", "quit", "выход"):
            return None
        if raw.isdigit() and 1 <= int(raw) <= n:
            return int(raw)
        say("  Введи число от 1 до %d." % n, S_MUTED)


class Term:
    """Размер терминала и поддержка цвета. Можно создать с фиксированным размером."""

    def __init__(self, width=None, height=None, color=True):
        self._fixed = width is not None and height is not None
        self.color = color
        self.width = width if width is not None else 80
        self.height = height if height is not None else 24
        if not self._fixed:
            self.refresh()

    def refresh(self):
        if self._fixed:
            return
        size = shutil.get_terminal_size((80, 24))
        self.width = max(1, size.columns)
        self.height = max(1, size.lines)

    def frame_width(self, cap=110):
        return max(20, min(self.width - 1, cap))


def too_small(term, need_w=MIN_W, need_h=MIN_H):
    return term.width < need_w or term.height < need_h


class Canvas:
    """Символьный холст с цветными клетками. Рисуем кадр целиком — так нет мерцания."""

    def __init__(self, width, height, fill=" ", fill_style=""):
        self.w = max(1, int(width))
        self.h = max(1, int(height))
        self.cells = [[(fill, fill_style) for _ in range(self.w)]
                      for _ in range(self.h)]

    def put(self, x, y, ch, style=""):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if not ch:
                return
            self.cells[y][x] = (ch[0], style)

    def text(self, x, y, text, style=""):
        if y < 0 or y >= self.h:
            return
        for i, ch in enumerate(str(text)):
            self.put(x + i, y, ch, style)

    def center_text(self, y, text, style=""):
        text = str(text)
        self.text(max(0, (self.w - len(text)) // 2), y, text, style)

    def right_text(self, x_right, y, text, style=""):
        text = str(text)
        self.text(x_right - len(text), y, text, style)

    def fill_rect(self, x, y, w, h, ch=" ", style=""):
        for yy in range(int(y), int(y) + int(h)):
            for xx in range(int(x), int(x) + int(w)):
                self.put(xx, yy, ch, style)

    def hline(self, x, y, w, ch=None, style=""):
        ch = ch or UI["h"]
        self.text(x, y, ch * max(0, int(w)), style)

    def vline(self, x, y, h, ch=None, style=""):
        ch = ch or UI["v"]
        for i in range(max(0, int(h))):
            self.put(x, y + i, ch, style)

    def box(self, x, y, w, h, style=S_BORDER, fill_style=""):
        if w < 2 or h < 2:
            return
        self.text(x, y, UI["tl"] + UI["h"] * (w - 2) + UI["tr"], style)
        for yy in range(y + 1, y + h - 1):
            self.put(x, yy, UI["v"], style)
            if fill_style:
                for xx in range(x + 1, x + w - 1):
                    self.put(xx, yy, " ", fill_style)
            self.put(x + w - 1, yy, UI["v"], style)
        self.text(x, y + h - 1, UI["bl"] + UI["h"] * (w - 2) + UI["br"], style)

    def render(self, color=True):
        lines = []
        for row in self.cells:
            parts = []
            current = None
            for ch, style in row:
                if color:
                    if style != current:
                        parts.append(style if style else RESET)
                        current = style
                parts.append(ch)
            if color and current:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)

    def plain_lines(self):
        return ["".join(ch for ch, _ in row) for row in self.cells]


def present(term, canvas):
    """Выводит кадр на место, не прокручивая экран."""
    sys.stdout.write("\x1b[H" + canvas.render(term.color) + "\x1b[J")
    sys.stdout.flush()


def write_canvas(term, canvas, newline=True):
    rendered = canvas.render(term.color)
    left = max(0, (term.width - 1 - canvas.w) // 2)
    if left:
        rendered = "\n".join(" " * left + line
                             for line in rendered.split("\n"))
    sys.stdout.write(rendered)
    if newline:
        sys.stdout.write("\n")
    sys.stdout.flush()


def show_page(term, canvas, newline=True):
    clear()
    write_canvas(term, canvas, newline)


def build_page(term, title="", body=(), subtitle="", footer="",
               max_width=94, accent=S_TITLE):
    """Собирает адаптивную страницу с рамкой. Возвращает Canvas."""
    width = max(44, min(term.width - 1, max_width))
    inner = width - 4
    rows = []

    def add_row(segments, indent=0, align="left"):
        rows.append({"segs": segments, "indent": indent, "align": align})

    def add_wrapped(text, style=S_TEXT, indent=0, align="left"):
        for line in wrap_text(text, max(8, inner - indent)):
            add_row([(line, style)], indent, align)

    for item in body:
        if item is None or item == "":
            add_row([])
            continue
        if isinstance(item, str):
            add_wrapped(item)
            continue
        if not isinstance(item, tuple):
            add_wrapped(str(item))
            continue
        kind = item[0]
        if kind == "text":
            add_wrapped(item[1], item[2] if len(item) > 2 else S_TEXT)
        elif kind == "center":
            add_wrapped(item[1], item[2] if len(item) > 2 else S_TEXT,
                        0, "center")
        elif kind == "rule":
            style = item[1] if len(item) > 1 else S_BORDER_DIM
            add_row([(UI["h"] * inner, style)])
        elif kind == "opt":
            number, text = item[1], item[2]
            prefix = "%2d. " % number
            lines = wrap_text(text, max(8, inner - 6))
            add_row([(prefix, accent), (lines[0], S_TEXT)], indent=1)
            for line in lines[1:]:
                add_row([("    " + line, S_TEXT)], indent=1)
        elif kind == "bar":
            label = str(item[1])
            value = float(item[2])
            maximum = float(item[3])
            bw = item[4] if len(item) > 4 else 16
            col = item[5] if len(item) > 5 else S_GREEN
            value = clamp(value, 0, maximum)
            pct = int(round(100.0 * value / maximum)) if maximum else 0
            label = label[:14]
            add_row([(label.ljust(15), S_MUTED),
                     (bar_text(value, maximum, bw), col),
                     (" %3d%%" % pct, S_MUTED)])
        elif kind == "score":
            label = str(item[1])[:20].ljust(21)
            value = float(item[2])
            col = item[3] if len(item) > 3 else S_ACCENT
            bw = max(8, min(22, inner - 27))
            add_row([(label, S_TEXT),
                     (bar_text(value, 100, bw), col),
                     (" %3d" % int(round(value)), col)])
        elif kind == "big":
            add_wrapped(item[1], item[2] if len(item) > 2 else accent,
                        0, "center")
        elif kind == "muted":
            add_wrapped(item[1], S_MUTED)
        elif kind == "gap":
            add_row([])
        else:
            add_wrapped(str(item))

    title_lines = wrap_text(title, inner) if title else []
    sub_lines = wrap_text(subtitle, inner) if subtitle else []
    footer_lines = wrap_text(footer, inner) if footer else []

    height = 3
    if title_lines:
        height += len(title_lines) + 1
    if sub_lines:
        height += len(sub_lines)
    if title_lines or sub_lines:
        height += 1
    height += len(rows)
    if footer_lines:
        height += len(footer_lines) + 1
    height = max(6, height)

    canvas = Canvas(width, height, fill=" ", fill_style=bg(17))
    canvas.box(0, 0, width, height, S_BORDER, bg(17))

    y = 1
    for line in title_lines:
        canvas.text(max(1, (width - len(line)) // 2), y, line, accent)
        y += 1
    for line in sub_lines:
        canvas.text(max(1, (width - len(line)) // 2), y, line, S_SUB)
        y += 1
    if title_lines or sub_lines:
        canvas.text(2, y, UI["h"] * inner, S_BORDER_DIM)
        y += 1

    for row in rows:
        total = sum(len(t) for t, _ in row["segs"])
        if row["align"] == "center":
            x = max(2, 2 + (inner - total) // 2)
        else:
            x = 2 + row["indent"]
        for text, style in row["segs"]:
            canvas.text(x, y, text, style)
            x += len(text)
        y += 1

    if footer_lines:
        y += 1
        for line in footer_lines:
            canvas.text(max(1, (width - len(line)) // 2), min(y, height - 2),
                        line, S_FAINT)
            y += 1
    return canvas


def draw_too_small(term):
    term.refresh()
    w = max(30, term.width - 1)
    h = max(5, min(9, term.height - 1))
    c = Canvas(w, h, fill=" ", fill_style=bg(17))
    c.box(0, 0, w, h, S_RED, bg(17))
    lines = [
        "Окно слишком маленькое",
        "Нужно хотя бы %d × %d" % (MIN_W, MIN_H),
        "Сейчас: %d × %d" % (term.width, term.height),
        "Увеличь окно — игра продолжится",
    ]
    for i, line in enumerate(lines):
        if 1 + i < h - 1:
            c.center_text(1 + i, line, S_RED if i == 0 else S_TEXT)
    present(term, c)


class Keys:
    """Чтение клавиш без Enter: стрелки, WASD, русская раскладка, пробел."""

    def __enter__(self):
        if os.name != "nt":
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        sys.stdout.write("\x1b[?25l")
        sys.stdout.flush()
        return self

    def __exit__(self, *exc):
        if os.name != "nt":
            termios.tcflush(self.fd, termios.TCIFLUSH)
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)
        else:
            while msvcrt.kbhit():
                msvcrt.getwch()
        sys.stdout.write("\x1b[?25h" + RESET + "\x1b[?5l")
        sys.stdout.flush()

    def flush(self):
        if os.name == "nt":
            while msvcrt.kbhit():
                msvcrt.getwch()
        else:
            termios.tcflush(self.fd, termios.TCIFLUSH)

    @staticmethod
    def _norm(ch):
        ch = ch.lower()
        mapping = {
            "ц": "up", "w": "up", "ы": "down", "s": "down",
            "ф": "left", "a": "left", "в": "right", "d": "right",
            " ": "space", "\r": "enter", "\n": "enter", "\t": "tab",
            "\x7f": "backspace", "\x1b": "escape",
        }
        return mapping.get(ch, ch)

    def get(self, timeout):
        if os.name == "nt":
            end = time.monotonic() + max(0.0, timeout)
            while time.monotonic() < end:
                if msvcrt.kbhit():
                    ch = msvcrt.getwch()
                    if ch in ("\x00", "\xe0"):
                        return {"H": "up", "P": "down", "K": "left",
                                "M": "right"}.get(msvcrt.getwch())
                    if ch == " ":
                        return "space"
                    return self._norm(ch)
                time.sleep(0.008)
            return None
        if not select.select([self.fd], [], [], max(0.0, timeout))[0]:
            return None
        b = os.read(self.fd, 1)
        if not b:
            return None
        if b == b"\x1b":
            seq = b""
            end = time.monotonic() + 0.025
            while time.monotonic() < end and select.select([self.fd], [], [], 0)[0]:
                seq += os.read(self.fd, 1)
            if not seq:
                return "escape"
            last = seq[-1:]
            return {b"A": "up", b"B": "down", b"C": "right",
                    b"D": "left"}.get(last)
        if b[0] >= 0xC0:
            n = 1 if b[0] < 0xE0 else 2 if b[0] < 0xF0 else 3
            b += os.read(self.fd, n)
        return self._norm(b.decode("utf-8", "ignore"))


# ------------------------------------------------------------------ данные --

EVENTS = [
    ("Налетает метель: -50 °C, ветер до 150 км/ч. Что делаешь?", [
        ("Стою один: у меня же толстый слой жира", False,
         "Одному против такого ветра не выстоять — тепло уходит быстро."),
        ("Встаю в плотную кучу вместе со всеми", True,
         "Верно! Внутри кучи температура поднимается до +20...+37 °C."),
        ("Ухожу к морю искать рыбу", False,
         "Далеко от колонии в метель опасно: можно заблудиться."),
    ]),
    ("Ты оказался на краю кучи, ветер дует в спину. Что делаешь?", [
        ("Остаюсь: это моё место навсегда", False,
         "Так ты замёрзнешь первым."),
        ("Потихоньку пробираюсь к центру, пингвины всё время меняются местами", True,
         "Да! Куча медленно движется: все по очереди бывают и с краю, и в тепле."),
        ("Залезаю соседу на спину", False,
         "Сосед недоволен, а теплее не стало."),
    ]),
    ("Ты папа. Яйцо лежит на твоих лапах под складкой кожи. Лапы мёрзнут. Что делаешь?", [
        ("Положу яйцо на лёд, пусть немного погреется", False,
         "Лёд убийственен для яйца: за несколько минут зародыш погибнет."),
        ("Переступаю, но яйцо с лап не выпускаю", True,
         "Верно! Лапы и складка кожи — единственное тёплое место для яйца."),
        ("Брошу яйцо: мне холодно", False,
         "Без папы яйцо не выживет."),
    ]),
    ("Ты не ел уже два месяца, мама-пингвиниха на море. Что делаешь?", [
        ("Съем немного снега и буду ждать, экономя силы", True,
         "Правильно! Папы-императоры могут голодать до 4 месяцев, живя за счёт жира."),
        ("Начну бегать, чтобы согреться", False,
         "Потеряешь драгоценную энергию."),
        ("Оставлю яйцо и побегу к морю", False,
         "Без присмотра яйцо погибнет."),
    ]),
    ("Мама вернулась с моря, вокруг тысячи одинаковых пингвинов. Как ей найти тебя?", [
        ("По запаху и цвету перьев", False,
         "Все пингвины пахнут и выглядят почти одинаково."),
        ("По голосу: зови её!", True,
         "Да! У каждого императорского пингвина свой неповторимый голос."),
        ("Наугад: любой папа подойдёт", False,
         "Нужно найти именно своего партнёра."),
    ]),
]

FOG_EVENTS = [
    ("В тумане не видно даже собственных лап. Где-то рядом пищит птенец. Что делаешь?", [
        ("Бегу на звук один, не оглядываясь", False,
         "В тумане легко потерять колонию и самому стать добычей."),
        ("Зову своих голосом и остаюсь рядом с кучей", True,
         "Верно! Голос — главный способ пингвинов находить друг друга."),
        ("Замираю и жду утра", False,
         "Одинокий неподвижный пингвин — лёгкая цель для хищника."),
    ]),
    ("В тумане мелькает огромная тень с острым клювом. Это поморник — хищная птица, "
     "которая ворует яйца и птенцов. Что делаешь?", [
         ("Громко кричу и вместе с соседями прогоняю её", True,
          "Да! Сообща пингвины защищают птенцов, а поморник чаще нападает на одиночек "
          "и неохраняемые гнёзда."),
         ("Убегаю, бросив птенца", False,
          "Без защиты птенец станет лёгкой добычей."),
         ("Притворяюсь камнем", False,
          "Поморник зорко видит добычу и такой фокус не обманет."),
     ]),
    ("Ты находишь пустое гнездо. Из-под льда доносится жуткий скрежет. Что делаешь?", [
        ("Иду на звук: надо разобраться", False,
         "Не лезь в темноту! Скрежет — это трескается лёд, там опасно."),
        ("Отхожу назад: туман скрывает трещины и тонкий лёд", True,
         "Верно! Страшный звук имел простое объяснение: лёд трещит от перепадов температуры."),
        ("Ныряю в трещину, вдруг там безопаснее", False,
         "В трещине можно застрять или оказаться под льдом без воздуха."),
    ]),
    ("Позади раздаётся твой собственный голос! Ты оборачиваешься, но там никого. Что это?", [
        ("Призрак пингвина", False,
         "Призраков нет, а паника только отнимает силы."),
        ("Эхо от ледяной стены: иду дальше к колонии", True,
         "Да! В тумане звук отражается ото льда и обманывает слух."),
        ("Бегу прямо на голос", False,
         "Эхо всегда обманывает: ты побежишь не туда."),
    ]),
    ("Туман редеет. На снегу видны следы, ведущие к морю. Чьи они?", [
        ("Следы пингвинов, которые ходят за рыбой и скользят на брюхе", True,
         "Да! Пингвины часто катятся по снегу на животе: так быстрее и экономнее."),
        ("Следы снежного человека", False,
         "Снежных людей не бывает, а вот пингвиний «тоборган» — настоящий."),
        ("Следы призрачного поморника", False,
         "Поморники летают, следов на снегу они почти не оставляют."),
    ]),
]

QUIZ = [
    ("Какой пингвин самый крупный?",
     ["Императорский", "Пингвин Адели", "Галапагосский"], 0,
     "Императорский пингвин вырастает больше 1 м и весит до 40 кг."),
    ("Где в дикой природе живут пингвины?",
     ["Только в Антарктиде", "В Южном полушарии", "В Арктике и Антарктике"], 1,
     "Пингвины живут только на юге Земли; галапагосский вид забрался почти к экватору."),
    ("Почему у пингвина чёрная спина и белое брюшко?",
     ["Чтобы не перегреваться", "Для маскировки в воде", "Чтобы привлекать самок"], 1,
     "Сверху пингвина не видно на тёмной воде, а снизу он сливается со светом."),
    ("Умеют ли пингвины летать?",
     ["Да, но очень низко", "Нет, крылья — ласты", "Только пока птенцы"], 1,
     "Крылья-ласты помогают пингвину быстро плыть: он как бы летит в воде."),
    ("Как пингвины избавляются от лишней соли?",
     ["Через железу у глаз", "Через кожу на лапах", "С потом во время бега"], 0,
     "Солёную воду они пьют, а излишки соли выводит железа над глазами. Иногда пингвин «чихает» ею."),
    ("Что самец пингвина Адели дарит самке?",
     ["Крупную свежую рыбу", "Камешек для гнезда", "Пуховое перо из груди"], 1,
     "Камни — ценный ресурс. Самцы их даже воруют друг у друга!"),
    ("Какая хищная птица ворует яйца и птенцов пингвинов?",
     ["Полярная сова", "Южный поморник", "Белоголовый орёл"], 1,
     "Поморники — главные «воры» колоний. Поэтому пингвины так бдительно охраняют гнёзда."),
    ("Кто подстерегает пингвинов в воде?",
     ["Белый медведь", "Морской леопард", "Полярный волк"], 1,
     "Белые медведи живут на Севере, а пингвины — на Юге, так что они не встречаются."),
    ("Сколько яиц откладывает императорский пингвин?",
     ["Одно яйцо", "Три яйца", "Десять яиц"], 0,
     "Всего одно, поэтому за ним ухаживают с невероятной заботой."),
    ("Как пингвины быстрее всего передвигаются по снегу?",
     ["Скользят на животе", "Прыгают на лапах", "Летают между льдинами"], 0,
     "Пингвиний «тоборган» — скольжение на брюхе — экономит силы и развивает хорошую скорость."),
]

RANKS = [
    (800, "Император Антарктиды", "♛"),
    (650, "Опытный пингвин-папа", "★"),
    (450, "Пингвин Адели", "✦"),
    (0, "Пушистый птенец", "·"),
]


def rank_for(score):
    for threshold, name, mark in RANKS:
        if score >= threshold:
            return name, mark
    return RANKS[-1][1], RANKS[-1][2]


def normalize(points, maximum):
    if maximum <= 0:
        return 0
    return int(round(100.0 * clamp(points / float(maximum), 0.0, 1.0)))


def score_dive(fish, lives):
    return normalize(fish * 10.0 + lives * 15.0, GOAL * 10.0 + 45.0)


def score_cave(chicks, lives, goal):
    return normalize(chicks * 20.0 + lives * 15.0, goal * 20.0 + 45.0)


def score_watch(hits, lives, waves):
    return normalize(hits * 10.0 + lives * 10.0, waves * 10.0 + 30.0)


def score_dance(earned, maximum):
    return normalize(earned, maximum)


def score_quiz(correct, total):
    return normalize(correct * 10.0, total * 10.0)


def level_intro(term, num, name, tagline, bullets, fact=None, accent=S_ACCENT):
    body = []
    for bullet in bullets:
        body.append(("text", "• " + bullet, S_TEXT))
    if fact:
        body.append(None)
        body.append(("text", "Факт: " + fact, S_CYAN))
    body.append(None)
    body.append(("center", "Enter — начать", S_MUTED))
    page = build_page(term,
                      title="УРОВЕНЬ %d · %s" % (num, name),
                      subtitle=tagline, body=body, max_width=90,
                      accent=accent)
    show_page(term, page)
    pause("  [Enter — вперёд] ")


def level_summary(term, name, points, note="", accent=S_ACCENT):
    color = S_GREEN if points >= 60 else accent
    body = [
        ("center", "%d / 100" % points, color),
        ("bar", "Результат", points, 100, 24, color),
    ]
    if note:
        body.append(None)
        body.append(("text", note, S_MUTED))
    page = build_page(term, title=name, body=body, max_width=78)
    show_page(term, page)
    pause()


def retry_or_skip(term, reason):
    body = [
        ("text", reason, S_RED),
        None,
        ("opt", 1, "Попробовать снова"),
        ("opt", 2, "Пропустить уровень"),
    ]
    page = build_page(term, title="Не вышло", body=body, max_width=72)
    show_page(term, page)
    pick = choose(2)
    if pick is None:
        return None
    return pick == 1


def too_small_wait(term):
    while too_small(term):
        clear()
        say("  Окно слишком маленькое для игры.", S_RED)
        say("  Нужно минимум %d × %d символов." % (MIN_W, MIN_H), S_MUTED)
        say("  Сейчас: %d × %d." % (term.width, term.height), S_MUTED)
        say()
        try:
            input("  [Enter — проверить снова] ")
        except EOFError:
            return
        term.refresh()
# --------------------------------------------------------------- заставка --

PENGUIN_ART = [
    "       .--.       ",
    "      / oo \\      ",
    "     |  <>  |     ",
    "      \\ __ /      ",
    "     .-''''-.     ",
    "    /  ____  \\    ",
    "   |  /    \\  |   ",
    "   | |      | |   ",
    "    \\|      |/    ",
    "     |      |     ",
    "    /|      |\\    ",
    "   /_|______|_\\   ",
]

PENGUIN_LOGO = [
    "██████╗ ███████╗███╗   ██╗ ██████╗ ██╗   ██╗██╗███╗   ██╗",
    "██╔══██╗██╔════╝████╗  ██║██╔════╝ ██║   ██║██║████╗  ██║",
    "██████╔╝█████╗  ██╔██╗ ██║██║  ███╗██║   ██║██║██╔██╗ ██║",
    "██╔═══╝ ██╔══╝  ██║╚██╗██║██║   ██║██║   ██║██║██║╚██╗██║",
    "██║     ███████╗██║ ╚████║╚██████╔╝╚██████╔╝██║██║ ╚████║",
    "╚═╝     ╚══════╝╚═╝  ╚═══╝ ╚═════╝  ╚═════╝ ╚═╝╚═╝  ╚═══╝",
]


def intro_animation(term):
    """Короткая живая заставка: сияние, снег и пингвин на льду."""
    if FAST:
        return
    term.refresh()
    if too_small(term):
        return
    rng = random.Random(7)
    stars = [(rng.randrange(max(1, term.width - 1)),
              rng.randrange(max(1, term.height - 8)),
              rng.randrange(20)) for _ in range(42)]
    flakes = [(rng.random(), rng.random(), rng.uniform(0.6, 1.8),
               rng.uniform(0.3, 1.0)) for _ in range(55)]
    start = time.monotonic()
    duration = 1.6
    while True:
        now = time.monotonic()
        elapsed = now - start
        if elapsed >= duration:
            break
        term.refresh()
        w = max(20, term.width - 1)
        h = max(10, term.height - 1)
        c = Canvas(w, h, fill=" ", fill_style=bg(17))

        # полярное сияние
        for band, col in enumerate((S_GREEN, S_PURPLE, S_CYAN)):
            for x in range(w):
                yy = int(2 + band * 2 + math.sin(x * 0.09 + now * 1.7 + band) * 1.3)
                if 0 <= yy < h:
                    c.put(x, yy, "~", col)

        # звёзды
        for sx, sy, phase in stars:
            if 0 <= sx < w and 0 <= sy < h:
                ch = UI["star"] if (int(now * 4) + phase) % 7 == 0 else UI["dot"]
                c.put(sx, sy, ch, S_FAINT)

        # снег
        for fx, fy, speed, drift in flakes:
            sx = int((fx * w + math.sin(now * 1.8 + fy * 12) * drift * 4) % max(1, w))
            sy = int((fy * h + now * speed * 26) % max(1, h))
            c.put(sx, sy, UI["snow"] if int(sx + sy) % 11 == 0 else UI["dot"],
                  S_ICE if int(sx + sy) % 3 == 0 else S_FAINT)

        # лёд
        ice_y = h - 2
        for x in range(w):
            c.put(x, ice_y, " ", bg(159))
            c.put(x, ice_y + 1, " ", bg(117))
            if x % 5 == 0:
                c.put(x, ice_y, "≈", bg(159) + fg(24))

        # пингвин выезжает на льду
        slide = clamp(elapsed / duration, 0.0, 1.0)
        art_w = len(PENGUIN_ART[0])
        px = int(-art_w + (w + art_w) * slide * 0.55)
        py = max(1, ice_y - len(PENGUIN_ART))
        for i, line in enumerate(PENGUIN_ART):
            c.text(px, py + i, line, S_WHITE if i > 3 else S_ICE)

        # заголовок
        if w >= len(PENGUIN_LOGO[0]) + 4:
            top = max(1, (h - len(PENGUIN_LOGO) - 8) // 2)
            for i, line in enumerate(PENGUIN_LOGO):
                c.text((w - len(line)) // 2, top + i, line, S_TITLE)
            c.center_text(top + 7, "ПУТЬ ИМПЕРАТОРА", S_ACCENT)
        else:
            c.center_text(2, "ПИНГВИН", S_TITLE)
            c.center_text(3, "ПУТЬ ИМПЕРАТОРА", S_ACCENT)
        present(term, c)
        time.sleep(0.055)


def title_card(term):
    clear()
    term.refresh()
    w = max(48, min(term.width - 1, 104))
    h = max(14, min(term.height - 1, 20))
    c = Canvas(w, h, fill=" ", fill_style=bg(17))
    c.box(0, 0, w, h, S_BORDER, bg(17))

    y = 2
    if w >= len(PENGUIN_LOGO[0]) + 2:
        for line in PENGUIN_LOGO:
            c.text(max(1, (w - len(line)) // 2), y, line, S_TITLE)
            y += 1
    else:
        c.center_text(y, "П И Н Г В И Н", S_TITLE)
        y += 1
    c.center_text(y, "ПУТЬ ИМПЕРАТОРА", S_ACCENT)
    y += 1
    c.center_text(y, "терминальная игра · цифровая орнитология", S_SUB)
    y += 1
    c.text(2, y, UI["h"] * (w - 4), S_BORDER_DIM)
    y += 2

    info = [
        ("9 испытаний · 6 динамических сцен · одна колония", S_TEXT),
        ("Охота · Слалом · Метель · Туман · Пещера", S_MUTED),
        ("Вахта · Переправа · Танец · Экзамен", S_MUTED),
        ("Стрелки / WASD · Esc — выход · Enter — выбор", S_SUB),
    ]
    for text, style in info:
        if y < h - 3:
            c.center_text(y, text, style)
            y += 1
    if y < h - 2:
        c.center_text(y, "Есть лёгкий хоррор и мигание экрана.", S_RED)
        y += 1
    if y < h - 1:
        c.center_text(y, WATERMARK, S_FAINT)
    write_canvas(term, c)


# ------------------------------------------------------ уровень 1: ныряние --

GOAL = 8
O2_MAX = 100.0


def dive_dims(term):
    w = max(12, min(32, (term.width - 8) // 3))
    h = max(8, min(16, term.height - 8))
    return w, h


def seal_step(seal, px, py, w, h):
    dx, dy = px - seal[0], py - seal[1]
    if abs(dx) >= abs(dy) and dx != 0:
        seal[0] += 1 if dx > 0 else -1
    elif dy != 0:
        seal[1] += 1 if dy > 0 else -1
    seal[0] = int(clamp(seal[0], 0, w - 1))
    seal[1] = int(clamp(seal[1], 1, h - 1))
    return seal


def draw_dive(term, w, h, px, py, fish, seal, caught, lives, o2,
              msg, msg_style, immune, t):
    pw = w * 3 + 2
    ph = h + 2
    c = Canvas(max(20, term.width - 1),
               max(10, min(term.height - 1, ph + 4)))
    ox = max(0, (c.w - pw) // 2)
    oy = 1

    # HUD
    x = ox
    c.text(x, 0, "Рыба ", S_MUTED)
    x += 5
    c.text(x, 0, "%d/%d" % (caught, GOAL), S_ACCENT)
    x += 6
    c.text(x, 0, "  Жизни ", S_MUTED)
    x += 8
    c.text(x, 0, hearts_text(lives), S_RED)
    x += 7

    c.text(x, 0, "  Воздух ", S_MUTED)
    x += 9
    o2col = S_GREEN if o2 > 35 else S_RED
    c.text(x, 0, bar_text(o2, O2_MAX, 12), o2col)
    x += 13
    c.text(x, 0, "%3d%%" % int(o2), S_MUTED)

    border = S_RED if (o2 < 22 and int(t * 7) % 2 == 0) else S_BORDER
    c.box(ox, oy, pw, ph, border, bg(17))

    levels = [39, 38, 37, 31, 25, 24, 18, 17]
    for gy in range(h):
        y = oy + 1 + gy
        if gy == 0:
            base = bg(159) + fg(24)
            for gx in range(w):
                c.text(ox + 1 + gx * 3, y, "▒▒▒", base)
            continue
        idx = min(len(levels) - 1,
                  int((gy - 1) * len(levels) / max(1, h - 1)))
        base = bg(levels[idx])
        for gx in range(w):
            c.text(ox + 1 + gx * 3, y, "   ", base)
            if (gx * 7 + gy * 13 + int(t * 2)) % 31 == 0:
                c.put(ox + 1 + gx * 3 + 1, y, UI["dot"], base + S_WATER)

    for f in fish:
        fx, fy = int(f["x"]), int(f["y"])
        if 0 <= fx < w and 0 <= fy < h:
            idx = min(len(levels) - 1,
                      int((fy - 1) * len(levels) / max(1, h - 1)))
            base = bg(levels[idx]) if fy > 0 else bg(159) + fg(24)
            c.text(ox + 1 + fx * 3, oy + 1 + fy, UI["fish"], base + S_GOLD)

    if 1 <= seal[1] < h:
        idx = min(len(levels) - 1,
                  int((seal[1] - 1) * len(levels) / max(1, h - 1)))
        base = bg(levels[idx])
        c.text(ox + 1 + seal[0] * 3, oy + 1 + seal[1], "=@=", base + S_RED)

    if not (immune > 0 and int(t * 12) % 2 == 0):
        py_row = int(clamp(py, 0, h - 1))
        if py_row == 0:
            base = bg(159) + fg(24)
        else:
            idx = min(len(levels) - 1,
                      int((py_row - 1) * len(levels) / max(1, h - 1)))
            base = bg(levels[idx])
        c.text(ox + 1 + px * 3, oy + 1 + py_row, "(')",
               base + (S_WHITE if py_row == 0 else S_CYAN))

    if py >= 2:
        idx = min(len(levels) - 1,
                  int((py - 2) * len(levels) / max(1, h - 1)))
        base = bg(levels[max(0, idx)])
        c.put(ox + 1 + px * 3 + 2, oy + py, "o", base + S_WATER)

    c.text(ox, oy + ph + 1, msg[:max(8, c.w - ox - 1)], msg_style)
    if c.h > oy + ph + 2:
        c.text(ox, oy + ph + 2,
               "Стрелки/WASD — плыть   Esc — выход   всплывай к льду",
               S_FAINT)
    present(term, c)


def dive_level(term):
    level_intro(
        term, 1, "ОХОТА",
        "Океан кормит колонию. Но и сам может съесть.",
        ["Поймай %d рыб ( ><> )." % GOAL,
         "Следи за воздухом: всплывай к верхнему льду.",
         "Морской леопард ( =@= ) быстрее, но его можно обмануть."],
        "Императорский пингвин ныряет глубже 500 метров и задерживает дыхание до 20 минут.",
        S_CYAN)
    while True:
        w, h = dive_dims(term)
        px, py = w // 2, 0
        fish = []
        seal = [w - 1, h - 1]
        caught, lives, o2 = 0, 3, O2_MAX
        immune = 0.0
        spawn_timer = 0.45
        fish_step = 0.0
        seal_timer = 0.0
        msg, msg_style = "Погружайся!", S_SUB
        msg_ttl = 2.5
        t = 0.0
        last = time.monotonic()
        won = False
        with Keys() as keys:
            while lives > 0 and caught < GOAL:
                term.refresh()
                if too_small(term):
                    draw_too_small(term)
                    time.sleep(0.1)
                    last = time.monotonic()
                    continue
                now = time.monotonic()
                dt = clamp(now - last, 0.0, 0.08)
                last = now
                t += dt

                while True:
                    k = keys.get(0)
                    if k is None:
                        break
                    if k == "escape":
                        return None
                    if k == "up":
                        py = max(0, py - 1)
                    elif k == "down":
                        py = min(h - 1, py + 1)
                    elif k == "left":
                        px = max(0, px - 1)
                    elif k == "right":
                        px = min(w - 1, px + 1)

                immune = max(0.0, immune - dt)
                msg_ttl -= dt
                if msg_ttl <= 0 and msg_style not in (S_SUB,):
                    msg, msg_style = "", S_SUB

                # Рыба
                spawn_timer -= dt
                if len(fish) < 5 and spawn_timer <= 0:
                    fish.append({"x": w - 1, "y": random.randint(1, h - 1)})
                    spawn_timer = random.uniform(0.30, 0.55)
                fish_step += dt
                while fish_step >= 0.15:
                    fish_step -= 0.15
                    for f in fish:
                        f["x"] -= 1
                    fish = [f for f in fish if f["x"] >= 0]
                for f in fish[:]:
                    if int(f["x"]) == px and int(f["y"]) == py:
                        fish.remove(f)
                        caught += 1
                        msg, msg_style = "Ням! Рыба поймана.", S_GOLD
                        msg_ttl = 1.6

                # Воздух
                if py == 0:
                    o2 = min(O2_MAX, o2 + 42.0 * dt)
                else:
                    o2 -= 9.0 * dt
                    if o2 <= 0:
                        lives -= 1
                        o2 = O2_MAX * 0.6
                        py = 0
                        msg = "Не хватило воздуха! Тебя выбросило на лёд."
                        msg_style = S_RED
                        msg_ttl = 2.5
                        if lives <= 0:
                            break

                # Леопард
                seal_timer += dt
                interval = max(0.22, 0.52 - 0.025 * caught)
                if seal_timer >= interval:
                    seal_timer = 0.0
                    seal_step(seal, px, py, w, h)
                if immune <= 0 and seal[0] == px and seal[1] == py:
                    lives -= 1
                    immune = 1.6
                    seal = [w - 1 if px < w // 2 else 0, h - 1]
                    msg = "Леопард укусил! Скорее на лёд!"
                    msg_style = S_RED
                    msg_ttl = 2.2
                    if lives <= 0:
                        break

                draw_dive(term, w, h, px, py, fish, seal, caught, lives,
                          o2, msg, msg_style, immune, t)
                elapsed = time.monotonic() - now
                if elapsed < 1.0 / 30.0:
                    time.sleep(1.0 / 30.0 - elapsed)

        if caught >= GOAL:
            points = score_dive(caught, lives)
            return points, "Поймано рыб: %d. Жизней осталось: %d." % (caught, lives)
        if lives <= 0:
            answer = retry_or_skip(term, "Леопард оказался быстрее...")
            if answer is None:
                return None
            if not answer:
                return 0, "Уровень пропущен."


# ------------------------------------------------- уровень 2: ледяной слалом --

class Obstacle:
    __slots__ = ("kind", "x", "y", "w", "h", "gap_x", "gap_w", "hit", "done")

    def __init__(self, kind, x, y, w, h, gap_x=0.0, gap_w=0.0):
        self.kind = kind
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.gap_x = gap_x
        self.gap_w = gap_w
        self.hit = False
        self.done = False


def slalom_dims(term):
    w = max(32, min(64, term.width - 8))
    h = max(8, min(20, term.height - 10))
    return w, h


def score_slalom(progress, lives, fish):
    return int(clamp(progress * 60.0 + lives * 10.0 + min(15.0, fish * 3.0),
                     0.0, 100.0))


class SlalomRun:
    def __init__(self, width, height, seed=0, goal=150.0):
        self.w = width
        self.h = height
        self.goal = goal
        self.rng = random.Random(seed)
        self.x = width / 2.0
        self.distance = 0.0
        self.speed = 8.0
        self.lives = 3
        self.fish = 0
        self.obstacles = []
        self.spawn_timer = 2.0
        self.immune = 0.0
        self.won = False
        self.dead = False
        self.last_event = ""

    def spawn(self):
        roll = self.rng.random()
        if roll < 0.38:
            # Две широкие трещины подряд — нечестно: пропускаем вторую.
            if any(o.kind == "crevasse" and o.y < 10 for o in self.obstacles):
                width = 3
                x = self.rng.uniform(1.0, self.w - width - 1.0)
                self.obstacles.append(Obstacle("fish", x, -2.0, width, 1))
                return
            gap_w = max(7.0, 11.0 - self.distance / 25.0)
            gap_x = self.rng.uniform(1.0, max(1.0, self.w - gap_w - 1.0))
            self.obstacles.append(
                Obstacle("crevasse", 0, -2.0, self.w, 2, gap_x, gap_w))
        elif roll < 0.66:
            width = 3
            x = self.rng.uniform(1.0, self.w - width - 1.0)
            self.obstacles.append(Obstacle("rock", x, -2.0, width, 2))
        else:
            width = 3
            x = self.rng.uniform(1.0, self.w - width - 1.0)
            self.obstacles.append(Obstacle("fish", x, -2.0, width, 1))

    def update(self, dt, steer=0.0):
        if self.won or self.dead:
            return
        self.speed = 9.0 + min(10.0, self.distance / 16.0)
        self.distance += self.speed * dt
        self.immune = max(0.0, self.immune - dt)
        self.x = clamp(self.x + steer * 34.0 * dt, 2.0, self.w - 3.0)

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn()
            self.spawn_timer = max(0.62, 1.05 - self.distance / 300.0)

        player_y = self.h - 3
        for o in self.obstacles:
            if o.done:
                continue
            o.y += self.speed * dt * 0.8
            if o.kind == "fish":
                if (abs(o.x + o.w / 2.0 - self.x) <= 2.3
                        and player_y - 1 <= o.y <= player_y + 1.5):
                    o.done = True
                    self.fish += 1
                    self.last_event = "fish"
                    continue
            elif not o.hit:
                overlap = (o.y + o.h >= player_y and o.y <= self.h - 1)
                if o.kind == "crevasse":
                    if overlap and not (o.gap_x <= self.x <= o.gap_x + o.gap_w):
                        self._hit(o)
                        if self.dead:
                            return
                else:
                    if overlap and abs(o.x + o.w / 2.0 - self.x) <= 2.6:
                        self._hit(o)
                        if self.dead:
                            return
        self.obstacles = [o for o in self.obstacles
                          if o.y < self.h + 3 and not o.done]
        if self.distance >= self.goal:
            self.won = True

    def _hit(self, obstacle):
        obstacle.hit = True
        if self.immune > 0:
            return
        self.lives -= 1
        self.immune = 1.2
        self.last_event = "hit"
        if self.lives <= 0:
            self.dead = True


def draw_slalom(term, run, msg, msg_style, t):
    w, h = run.w, run.h
    pw, ph = w + 2, h + 2
    c = Canvas(max(20, term.width - 1),
               max(10, min(term.height - 1, ph + 4)))
    ox = max(0, (c.w - pw) // 2)
    oy = 1

    progress = clamp(run.distance / run.goal, 0.0, 1.0)
    c.text(ox, 0, "Дистанция ", S_MUTED)
    c.text(ox + 10, 0, "%3d%%" % int(progress * 100), S_ACCENT)
    c.text(ox + 16, 0, bar_text(progress * 100, 100, 12), S_CYAN)
    c.text(ox + 30, 0, "  Рыба ", S_MUTED)
    c.text(ox + 37, 0, str(run.fish), S_GOLD)
    c.text(ox + 40, 0, "  Жизни ", S_MUTED)
    c.text(ox + 48, 0, hearts_text(run.lives), S_RED)

    c.box(ox, oy, pw, ph, S_BORDER, bg(153))
    ix, iy = ox + 1, oy + 1

    # небо и сияние
    sky_h = min(3, h)
    for y in range(sky_h):
        for x in range(w):
            c.put(ix + x, iy + y, " ", bg(17))
    for x in range(w):
        yy = int(1 + math.sin(x * 0.11 + t * 1.2) * 1.2)
        if 0 <= yy < sky_h:
            c.put(ix + x, iy + yy, "~", S_GREEN if x % 3 else S_PURPLE)
        if (x * 5 + int(t * 3)) % 23 == 0 and sky_h > 0:
            c.put(ix + x, iy, UI["dot"], S_FAINT)

    # снежный склон
    for y in range(sky_h, h):
        shade = bg(153) if y < sky_h + 3 else (bg(152) if (y // 2) % 2 else bg(159))
        for x in range(w):
            c.put(ix + x, iy + y, " ", shade)
    c.text(ix, iy + sky_h - 1, "─" * w, S_ICE)

    # препятствия
    for o in run.obstacles:
        oy_ = iy + int(o.y)
        if o.kind == "crevasse":
            for yy in range(o.h):
                y = oy_ + yy
                if not (iy <= y < iy + h):
                    continue
                for x in range(w):
                    if o.gap_x <= x <= o.gap_x + o.gap_w:
                        c.put(ix + x, y, "═", bg(159) + S_ICE)
                    else:
                        c.put(ix + x, y, "▓", bg(17) + fg(18))
        elif o.kind == "rock":
            for yy in range(o.h):
                y = oy_ + yy
                if iy <= y < iy + h:
                    c.text(ix + int(o.x), y, "▲▲▲", S_MUTED)
        else:
            y = oy_
            if iy <= y < iy + h:
                c.text(ix + int(o.x), y, UI["fish"], S_GOLD)

    # пингвин
    if not (run.immune > 0 and int(t * 14) % 2 == 0):
        px = int(run.x)
        py = iy + h - 3
        art = [" .-. ", "(o o)", "/|_|\\"]
        for i, line in enumerate(art):
            c.text(ix + px - 2, py + i, line, S_WHITE if i else S_CYAN)
    else:
        c.text(ix + int(run.x) - 1, iy + h - 2, "*", S_RED)

    c.text(ox, oy + ph + 1, msg[:max(8, c.w - ox - 1)], msg_style)
    if c.h > oy + ph + 2:
        c.text(ox, oy + ph + 2,
               "A/D или ←/→ — маневр   Esc — выход", S_FAINT)
    present(term, c)


def slalom_level(term):
    level_intro(
        term, 2, "ЛЕДЯНОЙ СЛАЛОМ",
        "С рыбой в клюве домой не летят. Домой скользят.",
        ["Неси улов в колонию по ледяному склону.",
         "Уворачивайся от трещин и камней, собирай рыбу.",
         "Скорость растёт сама. Держись!"],
        "По снегу пингвины часто скользят на животе: это быстрее ходьбы и экономит силы.",
        S_CYAN)
    while True:
        w, h = slalom_dims(term)
        run = SlalomRun(w, h, seed=random.randrange(10 ** 9))
        msg, msg_style = "Поехали!", S_SUB
        t = 0.0
        last = time.monotonic()
        steer_dir = 0
        steer_until = 0.0
        with Keys() as keys:
            while not run.won and not run.dead:
                term.refresh()
                if too_small(term):
                    draw_too_small(term)
                    time.sleep(0.1)
                    last = time.monotonic()
                    continue
                now = time.monotonic()
                dt = clamp(now - last, 0.0, 0.08)
                last = now
                t += dt
                while True:
                    k = keys.get(0)
                    if k is None:
                        break
                    if k == "escape":
                        return None
                    if k == "left":
                        steer_dir = -1
                        steer_until = now + 0.14
                    elif k == "right":
                        steer_dir = 1
                        steer_until = now + 0.14
                steer = steer_dir if now < steer_until else 0.0
                old_fish = run.fish
                run.update(dt, steer)
                if run.fish > old_fish:
                    msg, msg_style = "Рыба! +1", S_GOLD
                if run.last_event == "hit":
                    msg, msg_style = "Ой! Трещина или камень!", S_RED
                    run.last_event = ""
                    flash(1)
                draw_slalom(term, run, msg, msg_style, t)
                elapsed = time.monotonic() - now
                if elapsed < 1.0 / 30.0:
                    time.sleep(1.0 / 30.0 - elapsed)

        if run.won:
            points = score_slalom(1.0, run.lives, run.fish)
            return points, "Добрался до колонии. Рыбы: %d. Жизней: %d." % (
                run.fish, run.lives)
        if run.dead:
            answer = retry_or_skip(term, "Склон оказался круче...")
            if answer is None:
                return None
            if not answer:
                return 0, "Уровень пропущен."
# ------------------------------------------------------- уровень 3: метель --

def blizzard_level(term):
    level_intro(
        term, 3, "МЕТЕЛЬ",
        "Зима проверяет не скорость, а решения.",
        ["Пять событий антарктической зимы.",
         "Следи за Теплом, Силами и Яйцом.",
         "Ошибаться можно, но яйцо этого не прощает."],
        "В плотной куче императорских пингвинов температура внутри поднимается до +37 °C.",
        S_CYAN)
    heat, energy, egg = 70, 70, 100
    points = 0
    for i, (question, options) in enumerate(EVENTS, 1):
        options = options[:]
        random.shuffle(options)
        body = [
            ("bar", "Тепло", heat, 100, 18, S_GOLD),
            ("bar", "Силы", energy, 100, 18, S_GREEN),
            ("bar", "Яйцо", egg, 100, 18, S_RED if egg < 40 else S_CYAN),
            None,
            ("text", question, S_WHITE),
            None,
        ]
        for n, (text, ok, res) in enumerate(options, 1):
            body.append(("opt", n, text))
        page = build_page(term,
                          title="СОБЫТИЕ %d / %d" % (i, len(EVENTS)),
                          subtitle="Метель · зима в колонии",
                          body=body, max_width=88, accent=S_CYAN)
        show_page(term, page)
        pick = choose(len(options))
        if pick is None:
            return None
        text, ok, result = options[pick - 1]
        if ok:
            points += 20
            heat = min(100, heat + 5)
            energy = min(100, energy + 5)
            result_style = S_GREEN
            result_text = "✔ " + result
        else:
            heat = max(0, heat - 20)
            energy = max(0, energy - 15)
            egg = max(0, egg - 30)
            result_style = S_RED
            result_text = "✘ " + result
        feedback = [
            ("text", result_text, result_style),
            None,
            ("bar", "Тепло", heat, 100, 18, S_GOLD),
            ("bar", "Силы", energy, 100, 18, S_GREEN),
            ("bar", "Яйцо", egg, 100, 18, S_RED if egg < 40 else S_CYAN),
        ]
        page = build_page(term, title="ЧТО ПРОИЗОШЛО", body=feedback,
                          max_width=88)
        show_page(term, page)
        pause()

    clear()
    if egg > 0:
        slow("  Весной из яйца вылупился птенец. Ты справился, папа.", S_GREEN)
    else:
        slow("  Яйцо не удалось сохранить... Но ты запомнил, как надо.", S_RED)
    say()
    pause()
    return points, "Верных решений: %d из %d. Яйцо: %s." % (
        points // 20, len(EVENTS), "цело" if egg > 0 else "потеряно")


# -------------------------------------------------------- уровень 4: туман --

def fog_level(term):
    level_intro(
        term, 4, "ТУМАН",
        "Лёгкий хоррор. Слушай, думай, не паникуй.",
        ["Полярная ночь, туман и странные звуки.",
         "Пять событий. Выбирай, что делать.",
         "Паника отнимает Хладнокровие."],
        "Пингвины узнают друг друга по голосу: в тумане это важнее зрения.",
        S_PURPLE)
    clear()
    slow("  Полярная ночь. Туман лёг на колонию так внезапно,", "", 0.03)
    slow("  что ты не видишь даже собственных лап.", "", 0.03)
    slow("  Звуки стали глухими. Слева тихо скрипнул лёд...", "", 0.03)
    slow("  Соседи один за другим затихают. Слышно только твоё сердце.",
         S_RED, 0.04)
    say()
    pause()

    calm, points = 100, 0
    for i, (question, options) in enumerate(FOG_EVENTS, 1):
        options = options[:]
        random.shuffle(options)
        body = [
            ("bar", "Хладнокровие", calm, 100, 18,
             S_GREEN if calm > 40 else S_RED),
            None,
            ("text", question, S_WHITE),
            None,
        ]
        for n, (text, ok, res) in enumerate(options, 1):
            body.append(("opt", n, text))
        page = build_page(term,
                          title="ТУМАН · СОБЫТИЕ %d / %d" % (i, len(FOG_EVENTS)),
                          subtitle="Тише...", body=body, max_width=88,
                          accent=S_PURPLE)
        show_page(term, page)
        pick = choose(len(options))
        if pick is None:
            return None
        text, ok, result = options[pick - 1]
        if ok:
            points += 20
            calm = min(100, calm + 5)
            result_style = S_GREEN
            result_text = "✔ " + result
        else:
            calm = max(0, calm - 25)
            result_style = S_RED
            result_text = "✘ " + result
            flash(1)
        page = build_page(term, title="ГОЛОС ИЗ ТУМАНА",
                          body=[("text", result_text, result_style),
                                None,
                                ("bar", "Хладнокровие", calm, 100, 18,
                                 S_GREEN if calm > 40 else S_RED)],
                          max_width=88)
        show_page(term, page)
        pause()

    clear()
    if calm > 0:
        slow("  Туман медленно рассеивается. Ты выдержал.", S_GREEN)
    else:
        slow("  Ты едва держишься на лапах, но дошёл до утра.", S_YELLOW)
    say()
    slow("  Вдруг лёд под лапами хрустнул... и ушёл вниз.", S_RED, 0.04)
    slow("  Ты падаешь в тёмную ледяную пещеру...", S_RED, 0.04)
    say()
    pause()
    return points, "Верных решений: %d из %d. Хладнокровие: %d." % (
        points // 20, len(FOG_EVENTS), calm)


# ------------------------------------------------------- уровень 5: пещера --

def make_maze(cw, ch, rng=random):
    w, h = cw * 2 + 1, ch * 2 + 1
    grid = [["#"] * w for _ in range(h)]
    grid[1][1] = " "
    stack, seen = [(0, 0)], {(0, 0)}
    while stack:
        cx, cy = stack[-1]
        neighbours = [(cx + dx, cy + dy) for dx, dy in
                      ((1, 0), (-1, 0), (0, 1), (0, -1))
                      if 0 <= cx + dx < cw and 0 <= cy + dy < ch
                      and (cx + dx, cy + dy) not in seen]
        if neighbours:
            nx, ny = rng.choice(neighbours)
            grid[cy + ny + 1][cx + nx + 1] = " "
            grid[2 * ny + 1][2 * nx + 1] = " "
            seen.add((nx, ny))
            stack.append((nx, ny))
        else:
            stack.pop()
    for _ in range(max(1, cw * ch // 4)):
        x, y = rng.randint(1, w - 2), rng.randint(1, h - 2)
        if (x + y) % 2 == 1:
            grid[y][x] = " "
    return grid


def bfs(grid, start):
    dist = {start: 0}
    queue = [start]
    i = 0
    h, w = len(grid), len(grid[0])
    while i < len(queue):
        x, y = queue[i]
        i += 1
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in dist:
                if grid[ny][nx] != "#":
                    dist[(nx, ny)] = dist[(x, y)] + 1
                    queue.append((nx, ny))
    return dist


def cave_dims(term):
    cw = max(8, min(28, (term.width - 8) // 2))
    ch = max(5, min(12, (term.height - 12) // 2))
    return cw, ch


DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

EYES = r"""
      .-.        .-.
     ( O )      ( O )
      '-'        '-'
"""


def scare(text):
    clear()
    say(S_RED + BOLD + EYES + RESET)
    flash(2)
    say(S_RED + BOLD + "  " + text + RESET)
    nap(1.0)


def place_chicks(grid, start, exit_, dist, rng):
    candidates = [c for c in dist
                  if c not in (start, exit_) and dist[c] >= 5]
    candidates.sort(key=lambda c: dist[c], reverse=True)
    head = candidates[:max(8, len(candidates) // 2)]
    rng.shuffle(head)
    candidates = head + candidates[len(head):]
    chicks = []
    for c in candidates:
        if all(abs(c[0] - o[0]) + abs(c[1] - o[1]) >= 6 for o in chicks):
            chicks.append(c)
        if len(chicks) == 3:
            break
    for c in candidates:
        if len(chicks) == 3:
            break
        if c not in chicks:
            chicks.append(c)
    return set(chicks)


def cave_level(term):
    level_intro(
        term, 5, "ЛЕДЯНАЯ ПЕЩЕРА",
        "Тёмный лабиринт. Где-то ходит Тень поморника.",
        ["Найди трёх потерянных птенцов (o).",
         "Выведи их через дверь (⌂).",
         "Слушай сердце: чем чаще ТУК-ТУК, тем ближе Тень (Ж)."],
        "Пингвины ориентируются в темноте и в тумане по звуку и голосам соседей.",
        S_PURPLE)
    while True:
        cw, ch = cave_dims(term)
        grid = make_maze(cw, ch, random)
        h, w = len(grid), len(grid[0])
        start, exit_ = (1, 1), (w - 2, h - 2)
        ds = bfs(grid, start)
        chicks = place_chicks(grid, start, exit_, ds, random)
        goal = len(chicks)
        shadow = max(ds, key=ds.get)
        px, py = start
        got, lives = 0, 3
        shadow_timer = 0.0
        shadow_delay = 1.6
        explored = set()
        followers = []
        msg, msg_ttl = "Тихо...", 2.0
        t = 0.0
        last = time.monotonic()
        won = False
        with Keys() as keys:
            while lives > 0:
                term.refresh()
                if too_small(term):
                    draw_too_small(term)
                    time.sleep(0.1)
                    last = time.monotonic()
                    continue
                now = time.monotonic()
                dt = clamp(now - last, 0.0, 0.08)
                last = now
                t += dt
                msg_ttl -= dt
                if msg_ttl <= 0:
                    msg = ""

                step = None
                while True:
                    k = keys.get(0)
                    if k is None:
                        break
                    if k == "escape":
                        return None
                    if k in DIRS:
                        step = k
                if step:
                    dx, dy = DIRS[step]
                    nx, ny = px + dx, py + dy
                    if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] != "#":
                        if (nx, ny) == exit_ and got < goal:
                            msg, msg_ttl = "Дверь закрыта: найди всех птенцов!", 2.2
                        else:
                            followers = [(px, py)] + followers[:2]
                            px, py = nx, ny
                if (px, py) in chicks:
                    chicks.discard((px, py))
                    got += 1
                    msg, msg_ttl = "Пи-пи! Птенец нашёлся и бежит за тобой.", 2.4
                if (px, py) == exit_ and got >= goal:
                    won = True
                    break

                dist = bfs(grid, (px, py))
                shadow_timer += dt
                interval = max(0.20, 0.48 - 0.035 * got)
                if shadow_delay > 0:
                    shadow_delay -= dt
                elif shadow_timer >= interval:
                    shadow_timer = 0.0
                    sx, sy = shadow
                    nbs = [(sx + dx, sy + dy) for dx, dy in DIRS.values()
                           if 0 <= sx + dx < w and 0 <= sy + dy < h
                           and grid[sy + dy][sx + dx] != "#"]
                    if nbs:
                        if dist.get(shadow, 99) <= 14 or random.random() < 0.7:
                            shadow = min(nbs, key=lambda c: dist.get(c, 99))
                        else:
                            shadow = random.choice(nbs)

                if shadow == (px, py):
                    lives -= 1
                    scare("ТЕНЬ ПОЙМАЛА ТЕБЯ!")
                    keys.flush()
                    if lives <= 0:
                        break
                    px, py = start
                    shadow = max(ds, key=ds.get)
                    shadow_delay = 1.4
                    followers = []
                    explored.clear()
                    msg, msg_ttl = "Ты очнулся у входа. Соберись!", 2.4

                dist = bfs(grid, (px, py))
                sd = dist.get(shadow, 99)
                fear = clamp(1.0 - sd / 14.0, 0.0, 1.0)
                radius = 5.9 - 2.1 * fear + 0.45 * math.sin(t * 9.0)

                for yy in range(h):
                    for xx in range(w):
                        if ((xx - px) * 0.52) ** 2 + (yy - py) ** 2 <= radius ** 2:
                            explored.add((xx, yy))

                panel_w, panel_h = w + 2, h + 2
                canvas = Canvas(max(20, term.width - 1),
                                max(10, min(term.height - 1,
                                            panel_h + 6)))
                ox = max(0, (canvas.w - panel_w) // 2)
                oy = 2
                c = canvas

                c.text(ox, 0, "Птенцы ", S_MUTED)
                c.text(ox + 8, 0, "%d/%d" % (got, goal), S_GOLD)
                c.text(ox + 14, 0, "  Жизни ", S_MUTED)
                c.text(ox + 22, 0, hearts_text(lives), S_RED)
                c.text(ox + 29, 0, "  Тень: ", S_MUTED)
                if sd <= 4:
                    c.text(ox + 37, 0, "РЯДОМ!", S_RED)
                elif sd <= 9:
                    c.text(ox + 37, 0, "близко", S_YELLOW)
                else:
                    c.text(ox + 37, 0, "далеко", S_GREEN)

                if sd <= 4:
                    heart, hcol = "Сердце: ТУК-ТУК-ТУК-ТУК!!!", S_RED
                elif sd <= 9:
                    heart, hcol = "Сердце: тук... тук... тук...", S_YELLOW
                else:
                    heart, hcol = "Сердце: тук......... тук.........", S_MUTED
                c.text(ox, 1, heart, hcol)

                border = S_RED if (sd <= 4 and int(t * 6) % 2 == 0) else S_BORDER
                c.box(ox, oy, panel_w, panel_h, border, bg(17))
                ix, iy = ox + 1, oy + 1
                for yy in range(h):
                    for xx in range(w):
                        visible = ((xx - px) * 0.52) ** 2 + (yy - py) ** 2 <= radius ** 2
                        if (xx, yy) == (px, py):
                            ch = "@"
                            style = S_WHITE + bg(24)
                        elif visible and (xx, yy) == tuple(shadow):
                            ch = "Ж"
                            style = S_RED + bg(52)
                        elif visible and (xx, yy) in chicks:
                            ch = "o"
                            style = S_GOLD
                        elif (xx, yy) == exit_ and (xx, yy) in explored:
                            ch = UI["exit"] if got >= goal else "+"
                            style = S_GREEN if got >= goal else S_RED
                        elif (xx, yy) in followers and visible:
                            ch = "o"
                            style = S_YELLOW
                        elif grid[yy][xx] == "#":
                            if visible:
                                ch, style = "▓", S_CYAN
                            elif (xx, yy) in explored:
                                ch, style = "#", S_FAINT
                            else:
                                ch, style = " ", ""
                        else:
                            if visible:
                                ch, style = UI["dot"], S_MUTED
                            elif (xx, yy) in explored:
                                ch, style = UI["dot"], S_FAINT
                            else:
                                ch, style = " ", ""
                        c.put(ix + xx, iy + yy, ch, style)

                c.text(ox, oy + panel_h + 1, msg[:max(8, c.w - ox - 1)], S_MUTED)
                if c.h > oy + panel_h + 2:
                    c.text(ox, oy + panel_h + 2,
                           "Стрелки/WASD — идти   Esc — выход", S_FAINT)
                present(term, c)
                elapsed = time.monotonic() - now
                if elapsed < 1.0 / 30.0:
                    time.sleep(1.0 / 30.0 - elapsed)

        if won:
            points = score_cave(got, lives, goal)
            return points, "Птенцы спасены: %d/%d. Жизней: %d." % (
                got, goal, lives)
        if lives <= 0:
            answer = retry_or_skip(term, "Тьма сомкнулась...")
            if answer is None:
                return None
            if not answer:
                return 0, "Уровень пропущен."
# --------------------------------------------------- уровень 6: ночная вахта --

def watch_window(wave):
    return max(0.42, 1.15 - 0.065 * wave)


def draw_watch(term, kind, dirn, hits, lives, wave, waves, msg, msg_style,
               phase, t):
    pw = max(46, min(term.width - 1, 76))
    ph = 12
    c = Canvas(max(20, term.width - 1),
               max(10, min(term.height - 1, ph + 5)))
    ox = max(0, (c.w - pw) // 2)
    oy = 1

    c.text(ox, 0, "Волна ", S_MUTED)
    c.text(ox + 6, 0, "%d/%d" % (wave + 1, waves), S_ACCENT)
    c.text(ox + 13, 0, "  Отбито ", S_MUTED)
    c.text(ox + 22, 0, str(hits), S_GREEN)
    c.text(ox + 25, 0, "  Птенец ", S_MUTED)
    c.text(ox + 34, 0, hearts_text(lives), S_RED)

    border = S_RED if kind == "enemy" and phase == "eyes" else S_BORDER
    c.box(ox, oy, pw, ph, border, bg(17))
    ix, iy = ox + 1, oy + 1
    sw, sh = pw - 2, ph - 2

    for y in range(sh):
        for x in range(sw):
            style = bg(17)
            if y >= sh - 2:
                style = bg(117) if y == sh - 2 else bg(24)
            c.put(ix + x, iy + y, " ", style)
    for x in range(0, sw, 7):
        c.put(ix + x, iy + sh - 2, "≈", bg(117) + fg(24))
    for x in range(3, sw, 11):
        c.put(ix + x, iy + 1, UI["dot"], S_FAINT)
    c.text(ix + sw - 9, iy + 1, "(   )", S_FAINT)  # луна

    if phase == "eyes" and dirn:
        color = S_RED if kind == "enemy" else S_YELLOW
        positions = {
            "left": (ix + 3, iy + sh // 2),
            "right": (ix + sw - 10, iy + sh // 2),
            "up": (ix + (sw - 7) // 2, iy + 1),
        }
        ex, ey = positions[dirn]
        c.text(ex, ey, "(O) (O)", color)
        if kind == "enemy":
            c.text(ex + 1, ey + 1, "  ^  ", S_RED)
        else:
            c.text(ex + 1, ey + 1, "  .  ", S_YELLOW)
    elif phase == "quiet":
        c.text(ix + (sw - 5) // 2, iy + sh // 2, ". . .", S_FAINT)

    px = ix + (sw - 5) // 2
    py = iy + sh - 4
    art = [" .-. ", "(o o)", "/|_|\\"]
    for i, line in enumerate(art):
        c.text(px, py + i, line, S_WHITE if i else S_CYAN)
    c.text(px + 6, py + 2, "o", S_GOLD)

    c.text(ox, oy + ph + 1, msg[:max(8, c.w - ox - 1)], msg_style)
    if c.h > oy + ph + 2:
        c.text(ox, oy + ph + 2,
               "A/← слева   W/↑ сверху   D/→ справа   Esc — выход",
               S_FAINT)
    present(term, c)


def watch_level(term):
    level_intro(
        term, 6, "НОЧНАЯ ВАХТА",
        "Тьма смотрит на тебя. Смотри в оба.",
        ["Красные глаза — поморник. Нажми сторону, откуда он смотрит.",
         "Жёлтые глаза — свой пингвин. Не трогай его!",
         "Десять волн, скорость растёт."],
        "Поморники нападают на колонии, но сообща пингвины прогоняют хищника.",
        S_PURPLE)
    while True:
        lives, hits, waves = 3, 0, 10
        msg, msg_style = "Тихо... слишком тихо...", S_MUTED
        t = 0.0
        start = time.monotonic()
        with Keys() as keys:
            for wave in range(waves):
                kind = "friend" if random.random() < 0.22 else "enemy"
                dirn = random.choice(["left", "up", "right"])
                draw_watch(term, kind, None, hits, lives, wave, waves,
                           msg, msg_style, "quiet", t)
                quiet_until = time.monotonic() + random.uniform(0.55, 1.05)
                while time.monotonic() < quiet_until:
                    k = keys.get(0.03)
                    if k == "escape":
                        return None
                    t += 0.03
                keys.flush()
                draw_watch(term, kind, dirn, hits, lives, wave, waves,
                           "Смотри!", S_MUTED, "eyes", t)
                window = watch_window(wave)
                eyes_until = time.monotonic() + window
                pressed = None
                while time.monotonic() < eyes_until:
                    k = keys.get(0.02)
                    if k == "escape":
                        return None
                    if k in ("left", "right", "up"):
                        pressed = k
                        break
                ok = (pressed == dirn) if kind == "enemy" else (pressed is None)
                if ok:
                    hits += 1
                    msg = ("Прогнал поморника!" if kind == "enemy"
                           else "Это был свой. Молодец, что не тронул!")
                    msg_style = S_GREEN
                else:
                    lives -= 1
                    flash(1)
                    msg = ("Поморник схватил птенца!" if kind == "enemy"
                           else "Ты напугал своего пингвина!")
                    msg_style = S_RED
                draw_watch(term, kind, dirn, hits, lives, wave, waves,
                           msg, msg_style, "result", t)
                nap(0.7)
                keys.flush()
                if lives <= 0:
                    break
        if lives > 0:
            points = score_watch(hits, lives, waves)
            return points, "Отбито волн: %d/%d. Птенец цел." % (hits, waves)
        answer = retry_or_skip(term, "Птенца унесли...")
        if answer is None:
            return None
        if not answer:
            return 0, "Уровень пропущен."


# ---------------------------------------------------- уровень 7: переправа --

class Floe:
    __slots__ = ("x", "w", "fish")

    def __init__(self, x, w, fish=False):
        self.x = x
        self.w = w
        self.fish = fish


def build_floes(rng, goal=120.0):
    floes = [Floe(0.0, 15.0, False)]
    x = 15.0
    while True:
        progress = clamp(x / goal, 0.0, 1.0)
        gap = rng.uniform(2.2, min(4.8, 3.2 + 2.0 * progress))
        width = rng.uniform(max(6.0, 11.5 - 3.0 * progress),
                            max(7.5, 13.0 - 2.5 * progress))
        nx = x + gap
        if nx > goal:
            # Финальная льдина обязательно накрывает финиш: продлеваем её.
            floes[-1].w = max(floes[-1].w, goal + 6.0 - floes[-1].x)
            break
        floes.append(Floe(nx, width, rng.random() < 0.28))
        x = nx + width
    return floes


def score_floe(progress, lives, fish=0):
    return int(clamp(progress * 60.0 + lives * 12.0 + min(9.0, fish * 2.0),
                     0.0, 100.0))


class FloeRun:
    def __init__(self, seed=0, goal=120.0):
        self.rng = random.Random(seed)
        self.goal = goal
        self.floes = build_floes(self.rng, goal)
        self.x = 1.5
        self.y = 0.0
        self.vy = 0.0
        self.on_floe = True
        self.coyote = 0.0
        self.lives = 3
        self.fish = 0
        self.won = False
        self.dead = False
        self.splashes = 0
        self.current = 0
        self.flash = 0.0
        self.last_event = ""
        self._collect()

    def floe_at(self, x):
        for i, floe in enumerate(self.floes):
            if floe.x - 0.2 <= x <= floe.x + floe.w + 0.2:
                return i
        return None

    def _collect(self):
        idx = self.floe_at(self.x)
        if idx is None:
            return
        floe = self.floes[idx]
        if floe.fish:
            floe.fish = False
            self.fish += 1
            self.last_event = "fish"

    def _splash(self):
        self.lives -= 1
        self.splashes += 1
        self.last_event = "splash"
        self.flash = 0.6
        if self.lives <= 0:
            self.dead = True
            return
        behind = [i for i, f in enumerate(self.floes)
                  if f.x + f.w <= self.x + 0.5]
        idx = behind[-1] if behind else 0
        floe = self.floes[idx]
        self.x = floe.x + min(2.0, floe.w / 2.0)
        self.current = idx
        self.y = 0.0
        self.vy = 0.0
        self.on_floe = True
        self.coyote = 0.0
        self._collect()

    def update(self, dt, jump=False, steer=0.0):
        if self.won or self.dead:
            return
        self.flash = max(0.0, self.flash - dt)
        if jump and (self.on_floe or self.coyote > 0.0):
            self.vy = -7.5
            self.on_floe = False
            self.coyote = 0.0

        if self.on_floe:
            speed = max(1.2, 3.4 + steer * 1.4)
            self.x += speed * dt
            idx = self.floe_at(self.x)
            if idx is None:
                self.on_floe = False
                self.y = 0.0
                self.vy = 0.0
                self.coyote = 0.13
                self.last_event = "edge"
            else:
                self.current = idx
                self._collect()
        else:
            self.x += (8.5 + steer * 2.2) * dt
            self.vy += 20.0 * dt
            self.y += self.vy * dt
            self.coyote = max(0.0, self.coyote - dt)
            if self.y >= 0 and self.vy > 0:
                idx = self.floe_at(self.x)
                if idx is None:
                    self._splash()
                    return
                self.y = 0.0
                self.vy = 0.0
                self.on_floe = True
                self.current = idx
                self._collect()
        if self.x >= self.goal:
            self.won = True


def floe_dims(term):
    w = max(34, min(66, term.width - 8))
    h = max(9, min(16, term.height - 10))
    return w, h


def draw_floe(term, run, msg, msg_style, t):
    w, h = floe_dims(term)
    pw, ph = w + 2, h + 2
    c = Canvas(max(20, term.width - 1),
               max(10, min(term.height - 1, ph + 4)))
    ox = max(0, (c.w - pw) // 2)
    oy = 1
    progress = clamp(run.x / run.goal, 0.0, 1.0)
    c.text(ox, 0, "Переправа ", S_MUTED)
    c.text(ox + 11, 0, bar_text(progress * 100, 100, 14), S_CYAN)
    c.text(ox + 26, 0, " %3d%%" % int(progress * 100), S_ACCENT)
    c.text(ox + 34, 0, "  Рыба ", S_MUTED)
    c.text(ox + 41, 0, str(run.fish), S_GOLD)
    c.text(ox + 44, 0, "  Жизни ", S_MUTED)
    c.text(ox + 52, 0, hearts_text(run.lives), S_RED)

    border = S_RED if run.flash > 0 and int(t * 12) % 2 == 0 else S_BORDER
    c.box(ox, oy, pw, ph, border, bg(17))
    ix, iy = ox + 1, oy + 1
    water_y = iy + h - 5

    # небо
    for y in range(0, max(0, water_y - iy)):
        for x in range(w):
            c.put(ix + x, iy + y, " ", bg(17))
    for x in range(w):
        yy = int(1 + math.sin(x * 0.13 + t * 1.4) * 1.4)
        if 0 <= yy < max(1, water_y - iy):
            c.put(ix + x, iy + yy, "~", S_GREEN if x % 4 else S_PURPLE)
        if (x * 7 + int(t * 2)) % 19 == 0 and water_y - iy > 0:
            c.put(ix + x, iy, UI["dot"], S_FAINT)

    # вода
    for y in range(max(0, water_y - iy), h):
        for x in range(w):
            c.put(ix + x, iy + y, " ", bg(24 if y % 2 else 25))
    for x in range(w):
        c.put(ix + x, water_y, "≈" if (x + int(t * 3)) % 3 else "~",
              bg(24) + S_WATER)

    cam = max(0.0, run.x - 11.0)
    for floe in run.floes:
        sx = int(round(floe.x - cam))
        if sx + floe.w < 0 or sx >= w:
            continue
        for dx in range(max(0, sx), min(w, sx + int(floe.w))):
            c.put(ix + dx, iy + water_y - iy - 1, "▄", bg(24) + S_ICE)
            c.put(ix + dx, iy + water_y - iy, "█", bg(117) + fg(24))
            c.put(ix + dx, iy + water_y - iy + 1, "▒", bg(24) + S_CYAN)
        if floe.fish:
            fx = sx + int(floe.w / 2)
            if 0 <= fx < w - 2:
                c.text(ix + fx, iy + water_y - iy - 3, UI["fish"], S_GOLD)

    px = int(round(run.x - cam))
    feet = water_y - iy - 1 + int(round(clamp(run.y, -8, 0)))
    art = [" .-. ", "(o o)", "/|_|\\"]
    if run.flash > 0 and int(t * 14) % 2 == 0:
        pass
    else:
        for i, line in enumerate(art):
            y = feet - 2 + i
            if 0 <= y < h:
                c.text(ix + px - 2, iy + y, line,
                       S_WHITE if i < 2 else S_CYAN)

    if run.on_floe:
        floe = run.floes[run.current]
        if floe.x + floe.w - run.x < 3.5 and not run.won:
            c.text(ix + px - 2, iy + water_y - iy - 4, "Прыгай!", S_RED)

    c.text(ox, oy + ph + 1, msg[:max(8, c.w - ox - 1)], msg_style)
    if c.h > oy + ph + 2:
        c.text(ox, oy + ph + 2,
               "ПРОБЕЛ / ↑ — прыжок   A/D — баланс   Esc — выход",
               S_FAINT)
    present(term, c)


def floe_level(term):
    level_intro(
        term, 7, "ПЕРЕПРАВА",
        "Льдины дрейфуют. Ошибка — и ты в воде.",
        ["Беги по льдинам, прыгая через полыньи.",
         "ПРОБЕЛ или ↑ — прыжок. A/D — немного ускориться или притормозить.",
         "Жизни кончились — начни переправу заново."],
        "Пингвины отлично плавают, но на льдинах предпочитают экономить силы и прыгать.",
        S_CYAN)
    while True:
        run = FloeRun(seed=random.randrange(10 ** 9))
        msg, msg_style = "Прыгай вовремя!", S_SUB
        t = 0.0
        last = time.monotonic()
        steer_dir = 0
        steer_until = 0.0
        with Keys() as keys:
            while not run.won and not run.dead:
                term.refresh()
                if too_small(term):
                    draw_too_small(term)
                    time.sleep(0.1)
                    last = time.monotonic()
                    continue
                now = time.monotonic()
                dt = clamp(now - last, 0.0, 0.08)
                last = now
                t += dt
                jump = False
                while True:
                    k = keys.get(0)
                    if k is None:
                        break
                    if k == "escape":
                        return None
                    if k in ("space", "up"):
                        jump = True
                    elif k == "left":
                        steer_dir = -1
                        steer_until = now + 0.14
                    elif k == "right":
                        steer_dir = 1
                        steer_until = now + 0.14
                steer = steer_dir if now < steer_until else 0.0
                run.update(dt, jump, steer)
                if run.last_event == "splash":
                    msg, msg_style = "Бултых! Пингвины не тонут, но мокро.", S_RED
                    run.last_event = ""
                    flash(1)
                elif run.last_event == "fish":
                    msg, msg_style = "Рыба на льдине! +1", S_GOLD
                    run.last_event = ""
                draw_floe(term, run, msg, msg_style, t)
                elapsed = time.monotonic() - now
                if elapsed < 1.0 / 30.0:
                    time.sleep(1.0 / 30.0 - elapsed)

        if run.won:
            points = score_floe(1.0, run.lives, run.fish)
            return points, "Переправа пройдена. Рыбы: %d. Жизней: %d." % (
                run.fish, run.lives)
        if run.dead:
            answer = retry_or_skip(term, "Льдины оказались коварными...")
            if answer is None:
                return None
            if not answer:
                return 0, "Уровень пропущен."


# --------------------------------------------------------- уровень 8: танец --

LANE_ARROWS = ["←", "↓", "↑", "→"]
LANE_STYLES = [S_CYAN, S_GREEN, S_YELLOW, S_PINK]
LANE_KEYS = {"left": 0, "down": 1, "up": 2, "right": 3}


def build_dance_chart(rng, count=26):
    notes = []
    t = 1.6
    last_lane = -1
    for _ in range(count):
        lane = rng.randrange(4)
        while lane == last_lane and rng.random() < 0.65:
            lane = rng.randrange(4)
        notes.append((t, lane))
        last_lane = lane
        t += rng.choice([0.52, 0.60, 0.68, 0.76])
    return notes


def judge_dance(delta):
    delta = abs(delta)
    if delta <= 0.075:
        return "perfect", 100
    if delta <= 0.18:
        return "good", 65
    return "miss", 0


def dance_dims(term):
    w = max(30, min(48, term.width - 8))
    h = max(9, min(18, term.height - 9))
    return w, h


def draw_dance(term, now, notes, earned, combo, accuracy, fx, msg, msg_style, t):
    w, h = dance_dims(term)
    pw, ph = w + 2, h + 2
    c = Canvas(max(20, term.width - 1),
               max(10, min(term.height - 1, ph + 4)))
    ox = max(0, (c.w - pw) // 2)
    oy = 1
    c.text(ox, 0, "Очки ", S_MUTED)
    c.text(ox + 5, 0, str(earned), S_ACCENT)
    c.text(ox + 12, 0, "  Комбо ", S_MUTED)
    c.text(ox + 20, 0, "x%d" % combo, S_PINK if combo else S_MUTED)
    c.text(ox + 26, 0, "  Точность ", S_MUTED)
    c.text(ox + 37, 0, "%d%%" % int(round(accuracy * 100)), S_CYAN)

    pulse = S_PINK if int(t * 4) % 2 == 0 else S_BORDER
    c.box(ox, oy, pw, ph, pulse, bg(17))
    ix, iy = ox + 1, oy + 1
    target = iy + h - 4
    lane_w = max(5, w // 4)
    centers = [ix + lane * lane_w + lane_w // 2 for lane in range(4)]

    for lane, cx in enumerate(centers):
        for y in range(iy + 1, target):
            if (y - iy) % 2 == 0:
                c.put(cx, y, UI["dot"], S_FAINT)
        c.text(cx - 1, target, "[" + LANE_ARROWS[lane] + "]",
               LANE_STYLES[lane])
        if (lane + int(t * 5)) % 4 == 0:
            c.put(cx - 3, target, "·", S_BORDER_DIM)
            c.put(cx + 3, target, "·", S_BORDER_DIM)

    for note in notes:
        if note["judged"]:
            continue
        lane = note["lane"]
        yy = target - int(round((note["t"] - now) * 9.0))
        if iy + 1 <= yy <= target - 1:
            c.put(centers[lane], yy, LANE_ARROWS[lane], LANE_STYLES[lane])
            if abs(note["t"] - now) <= 0.18:
                c.text(centers[lane] - 1, target, "[" + LANE_ARROWS[lane] + "]",
                       S_WHITE)

    for lane, until in fx:
        if until > now:
            c.put(centers[lane], target - 1, "*", S_WHITE)

    c.text(ox, oy + ph + 1, msg[:max(8, c.w - ox - 1)], msg_style)
    if c.h > oy + ph + 2:
        c.text(ox, oy + ph + 2,
               "Стрелки / WASD — в такт   Esc — выход", S_FAINT)
    present(term, c)


def dance_level(term):
    level_intro(
        term, 8, "ТАНЕЦ КОЛОНИИ",
        "Полярное сияние, топот лап и песня без слов.",
        ["Стрелки падают к нижней линии.",
         "Нажимай стрелку или WASD, когда нота в рамке.",
         "Perfect — 100 очков, Good — 65. Держи комбо!"],
        "Императорские пингвины узнают партнёра по голосу и исполняют парные поклоны-танцы.",
        S_PINK)
    chart = build_dance_chart(random)
    notes = [{"t": t, "lane": lane, "judged": False} for t, lane in chart]
    max_score = 100 * len(notes)
    earned, combo, max_combo = 0, 0, 0
    perfect, good, missed = 0, 0, 0
    fx = []
    msg, msg_style = "Слушай ритм!", S_SUB
    start = time.monotonic()
    t = 0.0
    last = start
    with Keys() as keys:
        while True:
            term.refresh()
            if too_small(term):
                draw_too_small(term)
                time.sleep(0.1)
                last = time.monotonic()
                continue
            now_time = time.monotonic()
            dt = clamp(now_time - last, 0.0, 0.08)
            last = now_time
            t += dt
            now = now_time - start
            while True:
                k = keys.get(0)
                if k is None:
                    break
                if k == "escape":
                    return None
                if k in LANE_KEYS:
                    lane = LANE_KEYS[k]
                    candidates = [n for n in notes
                                  if not n["judged"] and n["lane"] == lane]
                    if candidates:
                        note = min(candidates, key=lambda n: abs(n["t"] - now))
                        delta = now - note["t"]
                        if abs(delta) <= 0.20:
                            grade, pts = judge_dance(delta)
                            note["judged"] = True
                            earned += pts
                            combo += 1
                            max_combo = max(max_combo, combo)
                            if grade == "perfect":
                                perfect += 1
                                msg, msg_style = "Perfect! ♪", S_PINK
                            else:
                                good += 1
                                msg, msg_style = "Good!", S_YELLOW
                            fx.append((lane, now + 0.25))
            for note in notes:
                if not note["judged"] and now > note["t"] + 0.18:
                    note["judged"] = True
                    missed += 1
                    combo = 0
                    msg, msg_style = "Мимо...", S_RED
            judged = perfect + good + missed
            accuracy = ((perfect + good * 0.65) / judged) if judged else 0.0
            draw_dance(term, now, notes, earned, combo, accuracy, fx,
                       msg, msg_style, t)
            elapsed = time.monotonic() - now_time
            if elapsed < 1.0 / 30.0:
                time.sleep(1.0 / 30.0 - elapsed)
            if now > notes[-1]["t"] + 1.4:
                break

    points = score_dance(earned, max_score)
    accuracy = ((perfect + good * 0.65) / max(1, len(notes)))
    return points, ("Perfect: %d, Good: %d, мимо: %d. Комбо: %d. "
                    "Точность: %d%%." % (perfect, good, missed, max_combo,
                                         int(round(accuracy * 100))))
# -------------------------------------------------------- уровень 9: экзамен --

def quiz_level(term):
    level_intro(
        term, 9, "ЭКЗАМЕН",
        "Старый мудрый пингвин задаёт вопросы.",
        ["Десять вопросов о настоящих пингвинах.",
         "За каждый верный ответ — 10 очков.",
         "После ответа будет короткое объяснение."],
        "Пингвины живут только в Южном полушарии. В Арктике их нет.",
        S_CYAN)
    correct_count = 0
    for i, (question, options, correct, fact) in enumerate(QUIZ, 1):
        order = list(range(len(options)))
        random.shuffle(order)
        body = [("text", question, S_WHITE), None]
        for n, idx in enumerate(order, 1):
            body.append(("opt", n, options[idx]))
        page = build_page(term,
                          title="ВОПРОС %d / %d" % (i, len(QUIZ)),
                          subtitle="Экзамен старого пингвина",
                          body=body, max_width=88)
        show_page(term, page)
        pick = choose(len(options))
        if pick is None:
            return None
        picked = order[pick - 1]
        if picked == correct:
            correct_count += 1
            result = "✔ Верно!"
            result_style = S_GREEN
        else:
            result = "✘ Не совсем. Правильный ответ: " + options[correct]
            result_style = S_RED
        page = build_page(
            term, title="ОТВЕТ",
            body=[("text", result, result_style), None,
                  ("text", fact, S_CYAN)], max_width=88)
        show_page(term, page)
        pause()
    points = score_quiz(correct_count, len(QUIZ))
    return points, "Верных ответов: %d из %d." % (correct_count, len(QUIZ))


# --------------------------------------------------------------------- финал --

SECRET = [
    "              ♛              ",
    "            .--.             ",
    "           |^_^ |            ",
    "           |:_/ |            ",
    "          //   \\ \\           ",
    "         (|     | )          ",
    "        /'\\_   _/`\\         ",
    "        \\___)=(___/          ",
]


def finish(term, name, results):
    total = sum(p for _, p, _ in results)
    maximum = 100 * len(results)
    rank, mark = rank_for(total)
    body = [("center", mark + "  " + rank, S_ACCENT), None,
            ("bar", "Итого", total, maximum, 28,
             S_GREEN if total >= maximum * 0.7 else S_ACCENT), None]
    for label, points, note in results:
        body.append(("score", label, points, S_ACCENT))
    body.append(None)
    body.append(("center", "Пингвин: " + name, S_TEXT))
    page = build_page(
        term, title="РЕЗУЛЬТАТЫ ЭКСПЕДИЦИИ",
        subtitle="Путь императора пройден",
        body=body, max_width=92,
        footer="Автор: D.A · Птицы и пингвины нуждаются в нашей защите.")
    show_page(term, page)
    pause()

    if total >= maximum * 0.87:
        clear()
        slow("  Секретная концовка: колония спасена,", S_YELLOW, 0.035)
        slow("  а Тень поморника больше не страшна.", S_YELLOW, 0.035)
        say()
        page = build_page(term, title="СЕКРЕТНАЯ КОНЦОВКА",
                          body=[("center", line, S_GOLD) for line in SECRET] +
                               [None, ("center", "Император Антарктиды", S_ACCENT)],
                          max_width=64)
        show_page(term, page)
        pause()

    clear()
    say()
    say("  Спасибо за игру!", S_GREEN)
    say("  Поддержим птиц — настоящих и вымышленных.", S_CYAN)
    say("  " + WATERMARK, S_FAINT)
    say()


def bye():
    clear()
    say()
    say("  Игра прервана. До встречи!", S_MUTED)
    say()


# ---------------------------------------------------------------------- main --

def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="ПИНГВИН: ПУТЬ ИМПЕРАТОРА — терминальная игра.")
    parser.add_argument("--fast", action="store_true",
                        help="без пауз и печатной машинки")
    parser.add_argument("--seed", type=int, default=None,
                        help="детерминированный случай")
    parser.add_argument("--no-color", action="store_true",
                        help="отключить ANSI-цвета")
    parser.add_argument("--version", action="version",
                        version="penguin_game %s" % VERSION)
    return parser.parse_args(argv)


def main(argv=None):
    global FAST, COLOR_ENABLED
    args = parse_args(argv)
    FAST = args.fast
    COLOR_ENABLED = (not args.no_color
                     and not os.environ.get("NO_COLOR")
                     and os.environ.get("TERM", "") != "dumb")
    if args.seed is not None:
        random.seed(args.seed)

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("Запусти игру в настоящем терминале: python3 penguin_game.py")
        return 0

    term = Term(color=COLOR_ENABLED)
    too_small_wait(term)
    intro_animation(term)
    title_card(term)
    try:
        name = input("  Как зовут твоего пингвина? ").strip()
    except EOFError:
        name = ""
    if not name:
        name = "Император"

    levels = [
        ("1. Охота", dive_level),
        ("2. Ледяной слалом", slalom_level),
        ("3. Метель", blizzard_level),
        ("4. Туман", fog_level),
        ("5. Пещера", cave_level),
        ("6. Ночная вахта", watch_level),
        ("7. Переправа", floe_level),
        ("8. Танец колонии", dance_level),
        ("9. Экзамен", quiz_level),
    ]
    results = []
    for label, runner in levels:
        term.refresh()
        result = runner(term)
        if result is None:
            bye()
            return 0
        points, note = result
        results.append((label, points, note))
        level_summary(term, label, points, note)
    finish(term, name, results)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.stdout.write("\x1b[?25h\x1b[?5l" + RESET + "\n  Пока-пока!\n")
        sys.stdout.flush()
