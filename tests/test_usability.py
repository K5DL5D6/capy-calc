import unittest
from decimal import Decimal

from calculator import Calculator
from display_format import fit_display, format_expression


class TestDisplayFormat(unittest.TestCase):
    def test_mathematical_notation(self):
        cases = {
            'sqr(5)': '5²', 'cube(5)': '5³', 'fact(5)': '5!',
            'inv(5)': '1/(5)', 'abs(-5)': '|−5|', '2^3': '2³',
            '2^-3': '2⁻³', '12+5': '12 + 5', '2*-3': '2 × −3',
            'sqrt(9)': '√(9)', 'asin(0.5)': 'sin⁻¹(0.5)',
            'pow10(3)': '10³', 'exp(-3)': 'e⁻³', 'sin(pi/2': 'sin(π ÷ 2',
            '1.25e+30': '1.25 × 10³⁰', '-1.25e-30': '−1.25 × 10⁻³⁰',
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertEqual(format_expression(expression), expected)

    def test_grouping_is_preserved(self):
        cases = {
            'sqr(-5)': '(−5)²', 'sqr((2+3))': '(2 + 3)²',
            'sqr(cube(3))': '(3³)²', 'sqr(5)^2': '(5²)²',
            '2^sqr(3)': '2^(3²)', '2^3^2': '2^3^2',
            '-2^2': '−2²', '(-2)^2': '(−2)²',
            '2^3.5': '2^3.5', 'pow10(3.5)^2': '(10^(3.5))²', '2/inv(3)': '2 ÷ (1/(3))',
            '1.25e+30+5': '(1.25 × 10³⁰) + 5',
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertEqual(format_expression(expression), expected)

    @staticmethod
    def measure(text, scale):
        return sum(4 if c in '.1' else 10 for c in text) * scale

    def test_fit_uses_measured_width_not_character_count(self):
        narrow = fit_display('111111', 30, self.measure)
        wide = fit_display('888888', 30, self.measure)
        self.assertEqual(narrow, ('111111', 1.0))
        self.assertLess(wide[1], narrow[1])

    def test_fit_keeps_full_text_if_possible(self):
        text = '3.141592653589793238462643383'
        fitted, scale = fit_display(text, 180, self.measure, result=True)
        self.assertEqual(fitted, text)
        self.assertLess(scale, 1.0)
        self.assertLessEqual(self.measure(fitted, scale), 180)

    def test_pi_abbreviation_keeps_leading_digits(self):
        text = '3.141592653589793238462643383'
        fitted, scale = fit_display(text, 80, self.measure, result=True)
        self.assertTrue(fitted.startswith('3.1415'))
        self.assertTrue(fitted.endswith('…'))
        self.assertLessEqual(self.measure(fitted, scale), 80)
        self.assertEqual(fit_display(text, 80, self.measure)[0], text)

    def test_scientific_abbreviation_keeps_significant_digits_and_exponent(self):
        text = '−3.141592653589793238462643383 × 10⁻³⁰'
        fitted, scale = fit_display(text, 100, self.measure, result=True)
        self.assertTrue(fitted.startswith('−3.14'))
        self.assertTrue(fitted.endswith('… × 10⁻³⁰'))
        self.assertLessEqual(self.measure(fitted, scale), 100)
        self.assertEqual(fit_display(text, 100, self.measure)[0], text)


class TestEditing(unittest.TestCase):
    def setUp(self):
        self.calc = Calculator()

    def enter(self, keys):
        for key in keys:
            self.calc.press(key)
        return self.calc.screen

    def test_negative_result_as_power_base(self):
        self.assertEqual(self.enter('2-5=^2='), '9')
        self.assertEqual(self.calc.history, '(−3)² =')
        self.assertEqual(self.enter('C-3^2='), '−9')
        self.assertEqual(self.enter('C2-5=+^2='), '9')

    def test_undo_postfix_functions(self):
        for key in ('x²', 'x³', '1/x', 'x!'):
            with self.subTest(key=key):
                self.calc.clear()
                self.enter(['2', '+', '5', key, '⌫'])
                self.assertEqual(self.calc.expression, '2+5')
                self.assertEqual(self.enter('='), '7')
        self.assertEqual(self.enter(['C', '3', 'x³', 'x²', '⌫']), '3³')
        self.assertEqual(self.enter('⌫'), '3')
        self.assertEqual(self.enter(['C', '(', '2', '+', '3', ')', 'x²', '⌫']), '(2 + 3)')

    def test_backspace_scientific_number(self):
        self.enter('1/10000000000=')
        self.assertEqual(self.calc.expression, '1e-10')
        self.assertEqual(self.enter('⌫'), '0')
        self.enter('C12/100000000000=')
        self.assertEqual(self.calc.expression, '1.2e-10')
        self.enter('⌫3')
        self.assertEqual(self.calc.expression, '1.3e-10')
        self.enter('=')
        self.assertEqual(self.calc.answer, Decimal('1.3e-10'))

    def test_incomplete_expression_notice_is_nonblocking(self):
        self.enter('5+=')
        self.assertEqual(self.calc.notice, 'Completa la expresión')
        self.assertEqual(self.calc.display_expression, '5 +')
        self.assertEqual(self.enter('3='), '8')
        self.assertFalse(self.calc.notice)

    def test_limit_feedback_preserves_expression(self):
        self.enter('1' * self.calc.MAX_EXPRESSION)
        previous = self.calc.expression
        self.enter('2')
        self.assertEqual(self.calc.expression, previous)
        self.assertIn('240', self.calc.notice)
        self.enter('⌫2')
        self.assertFalse(self.calc.notice)
        self.assertTrue(self.calc.expression.endswith('2'))

    def test_history_and_error_expression(self):
        self.enter('2+3=')
        self.assertEqual(self.calc.history, '2 + 3 =')
        self.enter('8/0=')
        self.assertEqual(self.calc.error, 'División entre cero')
        self.assertEqual(self.calc.display_expression, '8 ÷ 0')
        self.assertEqual(self.calc.history, '2 + 3 =')
        self.assertEqual(self.enter('⌫2='), '4')
        self.assertEqual(self.calc.history, '8 ÷ 2 =')
        self.enter('C')
        self.assertFalse(self.calc.history)

    def test_pi_display_retains_internal_precision(self):
        self.assertEqual(self.enter(['π', '=']), '3.141592653589793238462643383')
        self.assertEqual(self.calc.answer, Calculator.CONSTANTS['pi'])
        self.assertEqual(self.calc.expression, str(self.calc.answer))


if __name__ == '__main__':
    unittest.main()
