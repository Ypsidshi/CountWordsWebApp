"""Подсчёт частот длин слов в тексте.

Программа считывает текст, введённый с клавиатуры, и выводит таблицу:
первый столбец содержит длины слов (по возрастанию), второй столбец содержит
количество слов данной длины. Знаки препинания игнорируются.
"""

from collections import Counter
from typing import Callable, Dict, List, Tuple

# Заголовки столбцов итоговой таблицы
HEADER_LENGTH = "Длина слова"
HEADER_COUNT = "Количество слов"

LengthTable = List[Tuple[int, int]]


def read_text(input_func: Callable[[], str] = input) -> str:
    """Читает многострочный текст.

    Ввод завершается пустой строкой или концом потока (Ctrl+D; в консоли
    Windows Ctrl+Z, затем Enter). Возвращает введённые строки,
    объединённые символом перевода строки.
    """
    lines: List[str] = []
    while True:
        try:
            line = input_func()
        except EOFError:
            break
        if line.strip() == "":
            break
        lines.append(line)
    return "\n".join(lines)


def extract_words(text: str) -> List[str]:
    """Разбивает текст на слова.

    Слова разделяются пробельными символами (пробел, табуляция, перевод строки).
    Из каждого слова удаляются все символы, не являющиеся буквами или
    цифрами (знаки препинания, дефисы, кавычки, скобки и т. п.). Фрагменты,
    которые после удаления стали пустыми (например, тире между словами),
    в результат не попадают.
    """
    words: List[str] = []
    for token in text.split():
        word = "".join(ch for ch in token if ch.isalnum())
        if word:
            words.append(word)
    return words


def count_lengths(words: List[str]) -> Dict[int, int]:
    """Возвращает словарь «длина слова -> количество слов этой длины»."""
    return dict(Counter(len(word) for word in words))


def build_table(counts: Dict[int, int]) -> LengthTable:
    """Строит таблицу из пар (длина, количество), упорядоченную по длине."""
    return sorted(counts.items())


def word_length_table(text: str) -> LengthTable:
    """Полная обработка текста: слова -> частоты -> упорядоченная таблица."""
    return build_table(count_lengths(extract_words(text)))


def format_table(table: LengthTable) -> str:
    """Форматирует таблицу в текст с выравниванием по правому краю."""
    if not table:
        return "В тексте нет слов."
    width_len = max(len(HEADER_LENGTH), max(len(str(n)) for n, _ in table))
    width_cnt = max(len(HEADER_COUNT), max(len(str(c)) for _, c in table))
    lines = [
        f"{HEADER_LENGTH:>{width_len}} | {HEADER_COUNT:>{width_cnt}}",
        f"{'-' * width_len}-+-{'-' * width_cnt}",
    ]
    for length, count in table:
        lines.append(f"{length:>{width_len}} | {count:>{width_cnt}}")
    total = sum(count for _, count in table)
    lines.append(f"Всего слов: {total}")
    return "\n".join(lines)


def main() -> None:
    """Точка входа: ввод текста, обработка, вывод таблицы."""
    print("Введите текст. Для завершения ввода введите пустую строку "
          "(или нажмите Ctrl+D).")
    text = read_text()
    print()
    print(format_table(word_length_table(text)))


if __name__ == "__main__":
    main()
