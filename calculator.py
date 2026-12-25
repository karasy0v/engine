"""Калькулятор, преобразующий выражение в обратную польскую запись (ОПЗ)."""

import math
import re
import sys

UNARY_MINUS = "~"

# Оператор -> приоритет. Чем больше число, тем раньше выполняется.
PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, UNARY_MINUS: 3, "^": 4}
RIGHT_ASSOCIATIVE = {"^"}

TOKEN_PATTERN = re.compile(
    r"\s*(?:(?P<number>\d+(?:\.\d*)?|\.\d+)"
    r"|(?P<symbol>[-+*/^()])|(?P<bad>\S))",
    re.ASCII,
)


class CalculatorError(ValueError):
    """Ошибка в выражении или при его вычислении."""


def tokenize(expression: str) -> list[str]:
    """Разбивает строку на числа, операторы и скобки."""
    tokens = []
    for match in TOKEN_PATTERN.finditer(expression):
        if match["bad"]:
            raise CalculatorError(f"Недопустимый символ: {match['bad']!r}")
        tokens.append(match["number"] or match["symbol"])
    return tokens


def _is_number(token: str) -> bool:
    return token[0].isdigit() or token[0] == "."


def _must_pop(top: str, operator: str) -> bool:
    """Нужно ли вытолкнуть оператор top перед добавлением operator."""
    if top == "(":
        return False
    if operator in RIGHT_ASSOCIATIVE:
        return PRECEDENCE[top] > PRECEDENCE[operator]
    return PRECEDENCE[top] >= PRECEDENCE[operator]


def _read_operand(
    token: str, output: list[str], stack: list[str]
) -> bool:
    """Обрабатывает токен на месте операнда. True, если прочитано число."""
    if _is_number(token):
        output.append(token)
        return True
    if token == "(":
        stack.append(token)
    elif token == "-":
        stack.append(UNARY_MINUS)
    elif token != "+":  # унарный плюс ничего не меняет
        raise CalculatorError(f"Ожидалось число, получено {token!r}")
    return False


def _close_bracket(output: list[str], stack: list[str]) -> None:
    """Выталкивает операторы до открывающей скобки."""
    while stack and stack[-1] != "(":
        output.append(stack.pop())
    if not stack:
        raise CalculatorError("Лишняя закрывающая скобка")
    stack.pop()


def to_rpn(expression: str) -> list[str]:
    """Переводит инфиксное выражение в ОПЗ (алгоритм сортировочной станции)."""
    output: list[str] = []
    stack: list[str] = []
    expect_operand = True  # ждём число, «(» или унарный знак

    for token in tokenize(expression):
        if expect_operand:
            expect_operand = not _read_operand(token, output, stack)
        elif token == ")":
            _close_bracket(output, stack)
        elif token in PRECEDENCE:
            while stack and _must_pop(stack[-1], token):
                output.append(stack.pop())
            stack.append(token)
            expect_operand = True
        else:
            raise CalculatorError(f"Пропущен оператор перед {token!r}")

    if expect_operand:
        raise CalculatorError("Выражение пустое или не закончено")
    if "(" in stack:
        raise CalculatorError("Не закрыта скобка")
    return output + stack[::-1]


def _apply(operator: str, left: float, right: float) -> float:
    """Выполняет бинарную операцию."""
    try:
        if operator == "+":
            return left + right
        if operator == "-":
            return left - right
        if operator == "*":
            return left * right
        if operator == "/":
            return left / right
        return math.pow(left, right)
    except ZeroDivisionError as error:
        raise CalculatorError("Деление на ноль") from error
    except OverflowError as error:
        raise CalculatorError("Слишком большое число") from error
    except ValueError as error:
        raise CalculatorError("Операция не определена") from error


def evaluate_rpn(tokens: list[str]) -> float:
    """Вычисляет выражение, записанное в ОПЗ."""
    stack: list[float] = []
    for token in tokens:
        if token == UNARY_MINUS:
            if not stack:
                raise CalculatorError("Некорректная запись ОПЗ")
            stack.append(-stack.pop())
        elif token in PRECEDENCE:
            if len(stack) < 2:
                raise CalculatorError("Некорректная запись ОПЗ")
            right = stack.pop()
            left = stack.pop()
            stack.append(_apply(token, left, right))
        else:
            try:
                stack.append(float(token))
            except ValueError as error:
                raise CalculatorError(
                    f"Неизвестный токен: {token!r}"
                ) from error

        if not math.isfinite(stack[-1]):
            raise CalculatorError("Слишком большое или нечисловое значение")

    if len(stack) != 1:
        raise CalculatorError("Некорректная запись ОПЗ")
    return stack[0]


def calculate(expression: str) -> float:
    """Переводит выражение в ОПЗ и вычисляет его."""
    return evaluate_rpn(to_rpn(expression))


def process(expression: str) -> str:
    """Формирует ответ для пользователя: ОПЗ и результат."""
    try:
        rpn = to_rpn(expression)
        text = f"ОПЗ: {' '.join(rpn)}"
        return f"{text}\nРезультат: {evaluate_rpn(rpn):.12g}"
    except CalculatorError as error:
        return f"Ошибка: {error}"


def main() -> None:
    """Считает выражение из аргументов или запускает интерактивный режим."""
    if len(sys.argv) > 1:
        print(process(" ".join(sys.argv[1:])))
        return

    print("Калькулятор ОПЗ. Для выхода введите exit.")
    while True:
        try:
            expression = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if expression.lower() == "exit":
            break
        print(process(expression))


if __name__ == "__main__":
    main()
