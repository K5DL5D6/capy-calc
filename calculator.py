"""Lógica de cálculo independiente de la interfaz gráfica."""

import ast
import math
import re
from decimal import Decimal, DecimalException, DivisionByZero, localcontext

__version__ = "0.2.0-alpha.2"


class Calculator:
    OPERATORS = "+-*/^"
    MAX_EXPRESSION = 240
    NUMBER = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
    CONSTANTS = {
        "pi": Decimal("3.141592653589793238462643383"),
        "e": Decimal("2.718281828459045235360287471"),
    }
    FUNCTIONS = frozenset(("sin", "cos", "tan", "asin", "acos", "atan", "log", "ln",
                           "sqrt", "cbrt", "exp", "pow10", "abs", "sqr", "cube", "inv", "fact"))
    POSTFIX = {"x²": "sqr", "x³": "cube", "1/x": "inv", "x!": "fact"}

    def __init__(self):
        self.angle_mode = "DEG"
        self.answer = Decimal(0)
        self.clear()

    def clear(self):
        self.expression = "0"
        self.history = ""
        self.error = ""
        self.finished = False

    def set_angle_mode(self, mode):
        if mode not in ("DEG", "RAD"):
            raise ValueError("Unidad angular no admitida")
        self.angle_mode = mode

    @property
    def screen(self):
        if self.error:
            return self.error
        return self._display(self.expression)

    @staticmethod
    def _display(expression):
        expression = re.sub(r"\b(pi|sqrt|cbrt|asin|acos|atan|pow10|ans|sqr|cube|inv|fact|exp)\b",
                            lambda m: {"pi": "π", "sqrt": "√", "cbrt": "∛",
                                       "asin": "sin⁻¹", "acos": "cos⁻¹", "atan": "tan⁻¹",
                                       "pow10": "10^", "ans": "Ans", "sqr": "sqr",
                                       "cube": "cube", "inv": "inv", "fact": "fact", "exp": "e^"}[m.group()], expression)
        return expression.translate(str.maketrans({"*": "×", "/": "÷", "-": "−"}))

    def press(self, key):
        key = {"π": "pi", "Ans": "ans", "xʸ": "^", "√": "sqrt"}.get(key, key)
        if key == "C":
            self.clear()
            return
        if self.error:
            if key == "⌫":
                self.error = ""
            elif key in self.FUNCTIONS or key in (*self.CONSTANTS, "ans", "(", ".") or (
                len(key) == 1 and key.isdigit() and key.isascii()
            ):
                self.clear()
            else:
                return

        previous = self.expression
        if len(key) == 1 and key in "0123456789":
            self._digit(key)
        elif key == ".":
            self._decimal_point()
        elif len(key) == 1 and key in self.OPERATORS:
            self._operator(key)
        elif key == "⌫":
            self._backspace()
        elif key == "±":
            self._toggle_sign()
        elif key == "%":
            self._percent()
        elif key == "=":
            self._calculate()
        elif key in self.CONSTANTS or key == "ans":
            self._insert_value(key)
        elif key == "(":
            self._insert_value(key)
        elif key == ")":
            self._close_parenthesis()
        elif key in self.FUNCTIONS:
            if self.finished:
                self.expression = f"{key}({self.expression})"
                self._editing()
            else:
                self._insert_value(key + "(")
        elif key in self.POSTFIX:
            self._wrap_operand(self.POSTFIX[key])
        if key != "=" and len(self.expression) > self.MAX_EXPRESSION:
            self.expression = previous

    def _editing(self):
        self.finished = False
        self.history = ""

    def _prepare_number(self):
        if self.finished:
            self.expression = "0"
            self._editing()

    def _number_tail(self):
        match = self.NUMBER.search(self.expression)
        if match and match.start() and (self.expression[match.start() - 1].isalnum() or
                                        self.expression[match.start() - 1] in "._"):
            return None
        return match

    def _ends_value(self):
        return bool(self._number_tail() or self.expression.endswith((")", "pi", "e", "ans")))

    def _digit(self, digit):
        self._prepare_number()
        match = self._number_tail()
        if match and match.group() == "0":
            self.expression = self.expression[:match.start()] + digit
        elif not match and self._ends_value():
            self.expression += "*" + digit
        else:
            self.expression += digit

    def _decimal_point(self):
        self._prepare_number()
        match = self._number_tail()
        if match:
            if not any(c in match.group() for c in ".eE"):
                self.expression += "."
        else:
            self.expression += ("*" if self._ends_value() else "") + "0."

    def _insert_value(self, value):
        self._prepare_number()
        if self.expression == "0":
            self.expression = value
        else:
            self.expression += ("*" if self._ends_value() else "") + value

    def _close_parenthesis(self):
        if self.expression.count("(") > self.expression.count(")") and self._ends_value():
            self.expression += ")"

    def _operator(self, operator):
        expression = self.expression
        was_finished = self.finished
        self._editing()
        if expression == "0" and operator == "-" and not was_finished:
            self.expression = "-"
        elif expression in ("-", "+") or expression.endswith("("):
            if expression.endswith("(") and operator == "-":
                self.expression += "-"
        elif expression[-1] in self.OPERATORS:
            if operator == "-" and expression[-1] in "*/^+":
                self.expression += "-"
            elif len(expression) > 1 and expression[-1] == "-" and expression[-2] == "(":
                return
            elif len(expression) > 1 and expression[-1] == "-" and expression[-2] in self.OPERATORS:
                self.expression = expression[:-2] + operator
            else:
                self.expression = expression[:-1] + operator
        elif self._ends_value():
            self.expression += ("0" if expression.endswith(".") else "") + operator

    def _backspace(self):
        # Las funciones y constantes se eliminan como unidades.
        tail = re.search(r"[a-z][a-z0-9]*\(?$", self.expression)
        if tail and tail.group().rstrip("(") in self.FUNCTIONS | self.CONSTANTS.keys() | {"ans"}:
            if not self._number_tail():
                self.expression = self.expression[:tail.start()] or "0"
            else:
                self.expression = self.expression[:-1] or "0"
        else:
            self.expression = self.expression[:-1] or "0"
        if re.search(r"\d[eE][+-]$", self.expression):
            self.expression = self.expression[:-2] or "0"
        elif re.search(r"\d[eE]$", self.expression):
            self.expression = self.expression[:-1]
        self._editing()

    def _operand_start(self):
        expression = self.expression
        if expression.endswith(")"):
            depth = 0
            for i in range(len(expression) - 1, -1, -1):
                if expression[i] == ")":
                    depth += 1
                elif expression[i] == "(":
                    depth -= 1
                    if depth == 0:
                        name = re.search(r"[a-z][a-z0-9]*$", expression[:i])
                        return name.start() if name else i
            return None
        match = self._number_tail() or re.search(r"(?:\bpi|\be|\bans)$", expression)
        return match.start() if match else None

    def _signed_start(self):
        start = self._operand_start()
        if start is not None and start and self.expression[start - 1] == "-" and (
            start == 1 or self.expression[start - 2] in self.OPERATORS + "("
        ):
            return start - 1
        return start

    def _toggle_sign(self):
        start = self._operand_start()
        if start is None:
            return
        signed = self._signed_start()
        if signed != start:
            self.expression = self.expression[:signed] + self.expression[start:]
        else:
            self.expression = self.expression[:start] + "-" + self.expression[start:]
        self._editing()

    def _wrap_operand(self, function):
        start = self._signed_start()
        if start is not None:
            self.expression = self.expression[:start] + f"{function}({self.expression[start:]})"
            self._editing()

    def _percent(self):
        start = self._signed_start()
        if start is None:
            return
        operand = self.expression[start:]
        try:
            value = self._format(Decimal(operand) / Decimal(100))
        except DecimalException:
            value = f"({operand})/100"
            value = f"({value})"
        self.expression = self.expression[:start] + value
        self._editing()

    def _calculate(self):
        if self.finished or not self._ends_value():
            return
        expression = self.expression + ")" * (self.expression.count("(") - self.expression.count(")"))
        source = expression.replace("^", "**")
        try:
            with localcontext() as context:
                context.prec = 28
                context.Emax = 9999
                context.Emin = -9999
                value = +self._evaluate(ast.parse(source, mode="eval").body, source,
                                       self.angle_mode, self.answer)
                result = self._format(value)
            self.history = self._display(expression) + " ="
            self.expression = result
            self.answer = value
            self.finished = True
        except (ZeroDivisionError, DivisionByZero):
            self.error = "División entre cero"
        except (OverflowError, DecimalException):
            self.error = "Resultado fuera de rango"
        except (ValueError, TypeError):
            self.error = "Error de dominio"
        except (SyntaxError, RecursionError):
            self.error = "Expresión no válida"

    @classmethod
    def _evaluate(cls, node, source=None, angle_mode="DEG", answer=Decimal(0)):
        # Lista cerrada de nodos, funciones y constantes; nunca se ejecuta código.
        def evaluate(child):
            return cls._evaluate(child, source, angle_mode, answer)

        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Decimal(ast.get_source_segment(source, node) if source else str(node.value))
        if isinstance(node, ast.Name):
            if node.id == "ans":
                return answer
            if node.id in cls.CONSTANTS:
                return cls.CONSTANTS[node.id]
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return -evaluate(node.operand)
            if isinstance(node.op, ast.UAdd):
                return evaluate(node.operand)
        if isinstance(node, ast.BinOp):
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise ZeroDivisionError
                return left / right
            if isinstance(node.op, ast.Pow):
                return cls._power(left, right)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and
                node.func.id in cls.FUNCTIONS and len(node.args) == 1 and not node.keywords):
            return cls._function(node.func.id, evaluate(node.args[0]), angle_mode)
        raise ValueError("Operación no admitida")

    @staticmethod
    def _power(base, exponent):
        if abs(exponent) > 10000:
            raise OverflowError
        if base == 0 and exponent < 0:
            raise ZeroDivisionError
        if (base == 0 and exponent == 0) or (base < 0 and exponent != exponent.to_integral_value()):
            raise ValueError
        return base ** exponent

    @classmethod
    def _function(cls, name, value, angle_mode):
        if name == "sqrt":
            if value < 0:
                raise ValueError
            return value.sqrt()
        if name == "cbrt":
            if not value:
                return Decimal(0)
            with localcontext() as context:
                context.prec += 8
                magnitude = abs(value)
                root = magnitude ** (Decimal(1) / Decimal(3))
                root = (2 * root + magnitude / (root * root)) / 3
            return -root if value < 0 else +root
        if name in ("log", "ln"):
            if value <= 0:
                raise ValueError
            return value.log10() if name == "log" else value.ln()
        if name == "exp":
            if abs(value) > 23000:
                raise OverflowError
            return value.exp()
        if name == "pow10":
            return cls._power(Decimal(10), value)
        if name == "abs":
            return abs(value)
        if name == "sqr":
            return value ** 2
        if name == "cube":
            return value ** 3
        if name == "inv":
            if not value:
                raise ZeroDivisionError
            return Decimal(1) / value
        if name == "fact":
            if value < 0 or value != value.to_integral_value():
                raise ValueError
            if value > 1000:
                raise OverflowError
            return +Decimal(math.factorial(int(value)))
        if name in ("sin", "cos", "tan"):
            if angle_mode == "DEG":
                reduced = value % 360
                if reduced % 90 == 0:
                    return cls._quadrant(name, int(reduced / 90))
                radians = math.radians(float(reduced))
            else:
                pi = cls.CONSTANTS["pi"]
                if abs(value) <= 1000 * pi:
                    quadrant = (value * 2 / pi).to_integral_value()
                    if value == pi * quadrant / 2 or value == pi / 2 * quadrant:
                        return cls._quadrant(name, int(quadrant))
                radians = float(value)
            if not math.isfinite(radians):
                raise OverflowError
            if name == "tan" and abs(math.remainder(radians, math.pi)) == math.pi / 2:
                raise ValueError
            result = getattr(math, name)(radians)
        else:
            if name in ("asin", "acos") and abs(value) > 1:
                raise ValueError
            result = getattr(math, name)(float(value))
            if angle_mode == "DEG":
                result = math.degrees(result)
        return Decimal(format(result, ".15g"))

    @staticmethod
    def _quadrant(name, quadrant):
        quadrant %= 4
        if name == "tan" and quadrant % 2:
            raise ValueError
        exact = {"sin": (0, 1, 0, -1), "cos": (1, 0, -1, 0), "tan": (0, 0, 0, 0)}
        return Decimal(exact[name][quadrant])

    @staticmethod
    def _format(value):
        if not value.is_finite():
            raise OverflowError
        if not value:
            return "0"
        normalized = value.normalize()
        if normalized.adjusted() >= 18 or normalized.adjusted() <= -10:
            return format(normalized, "e")
        return format(normalized, "f")
