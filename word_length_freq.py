"""Подсчёт частот длин слов в тексте.

Программа считывает текст, введённый с клавиатуры, и выводит таблицу:
первый столбец содержит длины слов (по возрастанию), второй столбец содержит
количество слов данной длины. Знаки препинания игнорируются.
"""

import re
import sys
import unicodedata
from collections import Counter
from typing import Callable, Dict, List, Tuple

# Заголовки столбцов итоговой таблицы
HEADER_LENGTH = "Длина слова"
HEADER_COUNT = "Количество слов"

LengthTable = List[Tuple[int, int]]

ENCODING_ERROR = "Ошибка: текст должен быть в кодировке UTF-8."

# Дефис, апостроф и мягкий перенос внутри слова слово не разрывают
INNER_MARKS = re.compile(r"(?<=\w)[-\u00ad\u2010\u2011'\u2019]+(?=\w)")
# Точка и запятая между цифрами (3.14, 1,5) число не разрывают
NUMBER_SEPARATORS = re.compile(r"(?<=\d)[.,](?=\d)")
# Слово: непрерывная последовательность букв и цифр
WORD = re.compile(r"[^\W_]+")


def use_utf8_for_pipe() -> None:
    """Переключает перенаправленный стандартный ввод на UTF-8.

    Без этого Windows читает конвейер в кодировке системы и неверно
    считает длины русских слов. Ввод с клавиатуры не меняется.
    """
    if not sys.stdin.isatty():
        sys.stdin.reconfigure(encoding="utf-8-sig")


def read_text(input_func: Callable[[], str] = input) -> str:
    """Читает многострочный текст.

    Ввод завершается двумя пустыми строками подряд или концом потока
    (Ctrl+D; в консоли Windows Ctrl+Z, затем Enter). Одиночные пустые
    строки между абзацами сохраняются.
    """
    lines: List[str] = []
    while True:
        try:
            line = input_func()
        except EOFError:
            break
        if not line.strip() and lines and not lines[-1].strip():
            break
        lines.append(line)
    return "\n".join(lines).strip()


def extract_words(text: str) -> List[str]:
    """Разбивает текст на слова.

    Слово состоит из букв и цифр. Пробельные символы и знаки препинания
    разделяют слова, даже если после знака нет пробела. Дефис и апостроф
    внутри слова, а также точка и запятая внутри числа удаляются без
    разрыва: «кто-то» имеет длину 5.
    """
    text = unicodedata.normalize("NFC", text)
    text = INNER_MARKS.sub("", text)
    text = NUMBER_SEPARATORS.sub("", text)
    return WORD.findall(text)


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


def main() -> int:
    """Точка входа: ввод текста, обработка, вывод таблицы."""
    use_utf8_for_pipe()
    print("Введите текст. Для завершения дважды нажмите Enter на пустой "
          "строке.")
    try:
        text = read_text()
    except UnicodeDecodeError:
        print(ENCODING_ERROR, file=sys.stderr)
        return 1
    print()
    print(format_table(word_length_table(text)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
