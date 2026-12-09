"""Графический интерфейс программы подсчёта частот длин слов (tkinter).

Запуск: python word_length_gui.py
Логика обработки текста находится в модуле word_length_freq.
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Tuple

from word_length_freq import HEADER_COUNT, HEADER_LENGTH, word_length_table


def analyze(text: str) -> Tuple[List[Tuple[int, int]], int]:
    """Возвращает строки таблицы и общее число слов для заданного текста."""
    table = word_length_table(text)
    return table, sum(count for _, count in table)


class App(ttk.Frame):
    """Главное окно: поле ввода текста, кнопки и таблица результатов."""

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=10)
        self.master.title("Частоты длин слов")
        self.master.minsize(560, 420)
        self.pack(fill=tk.BOTH, expand=True)
        self._build_widgets()

    def _build_widgets(self) -> None:
        ttk.Label(self, text="Введите текст:").pack(anchor=tk.W)

        text_frame = ttk.Frame(self)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(2, 8))
        self.text = tk.Text(text_frame, height=8, wrap=tk.WORD, undo=True)
        text_scroll = ttk.Scrollbar(text_frame, command=self.text.yview)
        self.text.configure(yscrollcommand=text_scroll.set)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        text_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.focus_set()

        buttons = ttk.Frame(self)
        buttons.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(buttons, text="Подсчитать", command=self.calculate).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Очистить", command=self.clear).pack(side=tk.LEFT, padx=6)
        ttk.Label(buttons, text="Ctrl+Enter: подсчитать").pack(side=tk.RIGHT)

        self.tree = ttk.Treeview(self, columns=("length", "count"),
                                 show="headings", height=8)
        self.tree.heading("length", text=HEADER_LENGTH)
        self.tree.heading("count", text=HEADER_COUNT)
        self.tree.column("length", anchor=tk.CENTER, width=150)
        self.tree.column("count", anchor=tk.CENTER, width=150)
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.status = tk.StringVar(value="Введите текст и нажмите «Подсчитать».")
        ttk.Label(self, textvariable=self.status).pack(anchor=tk.W, pady=(8, 0))

        self.master.bind("<Control-Return>", lambda _e: self.calculate())

    def calculate(self) -> None:
        """Подсчитывает частоты длин слов и заполняет таблицу."""
        text = self.text.get("1.0", tk.END)
        table, total = analyze(text)
        self.tree.delete(*self.tree.get_children())
        for length, count in table:
            self.tree.insert("", tk.END, values=(length, count))
        self.status.set(f"Всего слов: {total}" if total else "В тексте нет слов.")

    def clear(self) -> None:
        """Очищает поле ввода и таблицу."""
        self.text.delete("1.0", tk.END)
        self.tree.delete(*self.tree.get_children())
        self.status.set("Введите текст и нажмите «Подсчитать».")
        self.text.focus_set()


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
