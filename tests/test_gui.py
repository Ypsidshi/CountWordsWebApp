"""Тесты графического интерфейса (требуют дисплей; без него пропускаются)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import word_length_gui as gui  # noqa: E402

try:
    import tkinter as tk
    _root = tk.Tk()
    _root.destroy()
    HAS_DISPLAY = True
except Exception:  # нет дисплея
    HAS_DISPLAY = False


class AnalyzeTest(unittest.TestCase):
    def test_analyze(self):
        table, total = gui.analyze("Мама мыла раму, и рама стояла.")
        self.assertEqual(table, [(1, 1), (4, 4), (6, 1)])
        self.assertEqual(total, 6)

    def test_analyze_empty(self):
        self.assertEqual(gui.analyze("  \n"), ([], 0))


@unittest.skipUnless(HAS_DISPLAY, "нет дисплея")
class WindowTest(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.app = gui.App(self.root)

    def tearDown(self):
        self.root.destroy()

    def rows(self):
        return [tuple(self.app.tree.item(i, "values")) for i in self.app.tree.get_children()]

    def test_calculate_fills_table(self):
        self.app.text.insert("1.0", "Мама мыла раму, и рама стояла.")
        self.app.calculate()
        self.assertEqual(self.rows(), [("1", "1"), ("4", "4"), ("6", "1")])
        self.assertEqual(self.app.status.get(), "Всего слов: 6")

    def test_recalculate_replaces_old_rows(self):
        self.app.text.insert("1.0", "а бб")
        self.app.calculate()
        self.app.text.delete("1.0", tk.END)
        self.app.text.insert("1.0", "ввв")
        self.app.calculate()
        self.assertEqual(self.rows(), [("3", "1")])

    def test_empty_text_message(self):
        self.app.calculate()
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.app.status.get(), "В тексте нет слов.")

    def test_clear(self):
        self.app.text.insert("1.0", "слово")
        self.app.calculate()
        self.app.clear()
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.app.text.get("1.0", tk.END).strip(), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
