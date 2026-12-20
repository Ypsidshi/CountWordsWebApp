"""Автоматические тесты программы подсчёта частот длин слов."""

import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import word_length_freq as wl  # noqa: E402

PROGRAM = os.path.join(os.path.dirname(__file__), "..", "word_length_freq.py")


class ExtractWordsTest(unittest.TestCase):
    def test_simple_sentence(self):
        self.assertEqual(wl.extract_words("мама мыла раму"), ["мама", "мыла", "раму"])

    def test_punctuation_ignored(self):
        self.assertEqual(wl.extract_words("Привет, мир! Как дела?"),
                         ["Привет", "мир", "Как", "дела"])

    def test_dash_between_words_is_dropped(self):
        self.assertEqual(wl.extract_words("дом — жилище"), ["дом", "жилище"])

    def test_hyphen_inside_word_is_ignored(self):
        self.assertEqual(wl.extract_words("кто-то"), ["ктото"])

    def test_extra_whitespace_and_newlines(self):
        self.assertEqual(wl.extract_words("  а   б\n\tв  "), ["а", "б", "в"])

    def test_digits_are_part_of_words(self):
        self.assertEqual(wl.extract_words("тест 2024 abc123"), ["тест", "2024", "abc123"])

    def test_latin_and_cyrillic(self):
        self.assertEqual(wl.extract_words("Hello, мир!"), ["Hello", "мир"])

    def test_punctuation_without_space_separates(self):
        self.assertEqual(wl.extract_words("раз,два,три"),
                         ["раз", "два", "три"])
        self.assertEqual(wl.extract_words("Москва—столица"),
                         ["Москва", "столица"])

    def test_number_with_separator_is_one_word(self):
        self.assertEqual(wl.extract_words("3.14 и 1,5"), ["314", "и", "15"])

    def test_only_punctuation(self):
        self.assertEqual(wl.extract_words("... !!! ??? —"), [])

    def test_empty(self):
        self.assertEqual(wl.extract_words(""), [])


class CountAndTableTest(unittest.TestCase):
    def test_count_lengths(self):
        self.assertEqual(wl.count_lengths(["а", "бв", "гд", "еёж"]), {1: 1, 2: 2, 3: 1})

    def test_table_sorted_ascending(self):
        text = "очень длинное слово и ещё два коротких"
        table = wl.word_length_table(text)
        lengths = [n for n, _ in table]
        self.assertEqual(lengths, sorted(lengths))

    def test_table_values(self):
        # слова: мама(4) мыла(4) раму(4) и(1) рама(4) стояла(6)
        table = wl.word_length_table("Мама мыла раму, и рама стояла.")
        self.assertEqual(table, [(1, 1), (4, 4), (6, 1)])

    def test_sum_of_counts_equals_number_of_words(self):
        text = "раз два три, четыре пять; шесть - семь восемь!"
        words = wl.extract_words(text)
        table = wl.word_length_table(text)
        self.assertEqual(sum(c for _, c in table), len(words))

    def test_gaps_in_lengths_are_not_listed(self):
        self.assertEqual(wl.word_length_table("а ааа"), [(1, 1), (3, 1)])

    def test_large_text(self):
        text = " ".join(["слово"] * 10000 + ["я"] * 5000)
        self.assertEqual(wl.word_length_table(text), [(1, 5000), (5, 10000)])

    def test_empty_text(self):
        self.assertEqual(wl.word_length_table(""), [])


class FormatTableTest(unittest.TestCase):
    def test_empty_table_message(self):
        self.assertEqual(wl.format_table([]), "В тексте нет слов.")

    def test_table_layout(self):
        out = wl.format_table([(1, 2), (10, 3)]).split("\n")
        self.assertIn("Длина слова", out[0])
        self.assertIn("Количество слов", out[0])
        self.assertTrue(out[2].rstrip().endswith("2"))
        self.assertTrue(out[3].rstrip().endswith("3"))
        self.assertEqual(out[-1], "Всего слов: 5")

    def test_columns_aligned(self):
        out = wl.format_table([(1, 2), (12, 345)]).split("\n")
        positions = {line.index("|") for line in out if "|" in line}
        self.assertEqual(len(positions), 1)


class ReadTextTest(unittest.TestCase):
    @staticmethod
    def feeder(lines):
        it = iter(lines)

        def read():
            return next(it)  # StopIteration не EOFError, поэтому оборачиваем
        return read

    def test_stops_on_empty_line(self):
        data = iter(["первая", "", "вторая", "", "", "лишняя"])
        self.assertEqual(wl.read_text(lambda: next(data)),
                         "первая\n\nвторая")

    def test_stops_on_eof(self):
        data = iter(["строка"])

        def read():
            try:
                return next(data)
            except StopIteration:
                raise EOFError
        self.assertEqual(wl.read_text(read), "строка")

    def test_immediate_empty_input(self):
        self.assertEqual(wl.read_text(lambda: ""), "")


class EndToEndTest(unittest.TestCase):
    def run_program(self, stdin_text):
        env = {**os.environ, "PYTHONUTF8": "1"}
        return subprocess.run([sys.executable, PROGRAM], input=stdin_text,
                              capture_output=True, text=True, encoding="utf-8",
                              env=env, check=True).stdout

    def test_example(self):
        out = self.run_program("Мама мыла раму, и рама стояла.\n\n")
        self.assertIn("Всего слов: 6", out)
        self.assertRegex(out, r"\b4 \|\s+4\b")

    def test_piped_input_without_empty_line(self):
        out = self.run_program("один два три")
        self.assertIn("Всего слов: 3", out)

    def test_utf8_pipe_with_system_encoding(self):
        env = {**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": "cp1251"}
        r = subprocess.run([sys.executable, PROGRAM], env=env,
                           input="Мама мыла раму".encode("utf-8"),
                           capture_output=True, check=True)
        self.assertRegex(r.stdout.decode("cp1251"), r"\b4 \|\s+3\b")

    def test_no_words(self):
        out = self.run_program("!!! ...\n")
        self.assertIn("В тексте нет слов.", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
