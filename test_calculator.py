"""Тесты калькулятора."""

import unittest
from unittest.mock import patch

from calculator import (
    CalculatorError,
    calculate,
    evaluate_rpn,
    main,
    process,
    to_rpn,
    tokenize,
)


class TokenizeTest(unittest.TestCase):
    """Разбор строки на токены."""

    def test_numbers_and_operators(self):
        """Пробелы игнорируются, дробные числа не разрываются."""
        self.assertEqual(tokenize(" 3.5+ .5*(2) "),
                         ["3.5", "+", ".5", "*", "(", "2", ")"])

    def test_bad_symbol(self):
        """Посторонние символы вызывают ошибку."""
        for expression in ("2 & 3", "abc", "2,5", "."):
            with self.subTest(expression=expression), \
                    self.assertRaises(CalculatorError):
                tokenize(expression)


class ToRpnTest(unittest.TestCase):
    """Преобразование в ОПЗ."""

    def test_conversion(self):
        """Приоритеты, скобки, ассоциативность и унарные знаки."""
        cases = {
            "2 + 3": "2 3 +",
            "2 + 3 * 4": "2 3 4 * +",
            "(2 + 3) * 4": "2 3 + 4 *",
            "8 - 3 - 2": "8 3 - 2 -",
            "2 ^ 3 ^ 2": "2 3 2 ^ ^",
            "-2 ^ 2": "2 2 ^ ~",
            "2 ^ -2": "2 2 ~ ^",
            "-2 * 3": "2 ~ 3 *",
            "--5": "5 ~ ~",
            "+5": "5",
            "3 + 4 * 2 / (1 - 5) ^ 2": "3 4 2 * 1 5 - 2 ^ / +",
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertEqual(" ".join(to_rpn(expression)), expected)

    def test_syntax_errors(self):
        """Синтаксически неверные выражения отклоняются."""
        for expression in ("", "  ", "2 +", "* 2", "(2 + 3", "2 + 3)",
                           "()", "2 3", "2(3)", "1.2.3"):
            with self.subTest(expression=expression), \
                    self.assertRaises(CalculatorError):
                to_rpn(expression)


class CalculateTest(unittest.TestCase):
    """Вычисление результата."""

    def test_results(self):
        """Значения выражений."""
        cases = {
            "2 + 3 * 4": 14,
            "(2 + 3) * 4": 20,
            "10 / 4": 2.5,
            "2 ^ 3 ^ 2": 512,
            "-2 ^ 2": -4,
            "(-2) ^ 2": 4,
            "2 ^ -2": 0.25,
            "0.1 + 0.2": 0.3,
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertAlmostEqual(calculate(expression), expected)

    def test_math_errors(self):
        """Математически невозможные операции."""
        for expression in ("1 / 0", "0 ^ -1", "(-8) ^ 0.5",
                           "10 ^ 1000", "9" * 400):
            with self.subTest(expression=expression[:20]), \
                    self.assertRaises(CalculatorError):
                calculate(expression)

    def test_bad_rpn(self):
        """Неверная запись ОПЗ."""
        for tokens in ([], ["+"], ["~"], ["1", "2"], ["x"]):
            with self.subTest(tokens=tokens), \
                    self.assertRaises(CalculatorError):
                evaluate_rpn(tokens)


class InterfaceTest(unittest.TestCase):
    """Консольный интерфейс."""

    def test_process(self):
        """Формат ответа и сообщения об ошибке."""
        self.assertEqual(process("2+2"), "ОПЗ: 2 2 +\nРезультат: 4")
        self.assertEqual(process("1/0"), "Ошибка: Деление на ноль")

    def test_main_with_arguments(self):
        """Выражение из аргументов командной строки."""
        with patch("sys.argv", ["calculator.py", "2", "*", "5"]), \
                patch("builtins.print") as output:
            main()
        output.assert_called_once_with("ОПЗ: 2 5 *\nРезультат: 10")

    def test_interactive_mode(self):
        """Интерактивный режим завершается по exit и концу ввода."""
        for inputs in (["1+1", "exit"], ["1+1", EOFError]):
            with self.subTest(inputs=inputs), \
                    patch("sys.argv", ["calculator.py"]), \
                    patch("builtins.input", side_effect=inputs), \
                    patch("builtins.print") as output:
                main()
                output.assert_any_call("ОПЗ: 1 1 +\nРезультат: 2")


if __name__ == "__main__":
    unittest.main()
