import ast
import unittest
from decimal import Decimal

from calculator import Calculator, __version__


class TestScientific(unittest.TestCase):
    def setUp(self):
        self.calc = Calculator()

    def enter(self, keys):
        for key in keys:
            self.calc.press(key)
        return self.calc.screen

    def check_cases(self, cases):
        for keys, expected in cases:
            with self.subTest(keys=keys):
                self.calc.clear()
                self.assertEqual(self.enter(keys), expected)

    def test_parentheses_and_implicit_multiplication(self):
        self.check_cases((("(2+3)*4=", "20"), ("2(3+4)=", "14"),
                          ("(2+3)(4+1)=", "25"), ("(2+3)4=", "20"),
                          ("2(3+4=", "14")))

    def test_powers_and_precedence(self):
        self.check_cases((("2^3^2=", "512"), ("2^-3=", "0.125"),
                          ("-2^2=", "−4"), ("(-2)^2=", "4"), ("2+3^2=", "11")))

    def test_roots(self):
        self.check_cases(((['sqrt', '8', '1', '='], '9'),
                          (['cbrt', '-', '2', '7', '='], '−3'),
                          (['cbrt', '1', '0', '0', '0', '='], '10'),
                          (['cbrt', '6', '4', '='], '4')))

    def test_trigonometry_degrees(self):
        self.check_cases(((['sin', '3', '0', '='], '0.5'),
                          (['cos', '-', '6', '0', '='], '0.5'),
                          (['tan', '4', '5', '='], '1'),
                          (['sin', '1', '8', '0', '='], '0'),
                          (['sin', '-', '9', '0', '='], '−1')))

    def test_trigonometry_radians(self):
        self.calc.set_angle_mode('RAD')
        self.check_cases(((['sin', 'π', '/', '2', '='], '1'),
                          (['cos', 'π', '='], '−1'), (['sin', 'π', '='], '0'),
                          (['tan', 'π', '/', '4', '='], '1')))
        self.assertEqual(self.calc.angle_mode, 'RAD')

    def test_inverse_trigonometry(self):
        self.check_cases(((['asin', '0', '.', '5', '='], '30'),
                          (['acos', '0', '='], '90'), (['atan', '1', '='], '45')))
        self.calc.clear()
        self.calc.set_angle_mode('RAD')
        self.enter(['atan', '1', '='])
        self.assertAlmostEqual(float(self.calc.answer), 0.7853981633974483, places=14)

    def test_logarithms_and_exponentials(self):
        self.check_cases(((['log', '1', '0', '0', '='], '2'),
                          (['ln', '1', '='], '0'), (['pow10', '3', '='], '1000'),
                          (['exp', '0', '='], '1')))
        self.calc.clear()
        self.enter(['ln', 'e', '='])
        self.assertAlmostEqual(float(self.calc.answer), 1.0, places=14)

    def test_constants(self):
        self.enter(['2', 'π', '='])
        self.assertAlmostEqual(float(self.calc.answer), 6.283185307179586, places=14)
        self.assertEqual(self.enter(['C', 'e', '=']), '2.718281828459045235360287471')

    def test_postfix_functions(self):
        self.check_cases(((['2', '+', '3', 'x²', '='], '11'),
                          (['3', 'x³', 'x²', '='], '729'),
                          (['5', 'x!', '='], '120'), (['0', 'x!', '='], '1'),
                          (['4', '1/x', '='], '0.25'),
                          (['(', '2', '+', '3', ')', 'x²', '='], '25'),
                          (['pow10', '3', ')', 'x²', '='], '1000000'),
                          (['abs', '-', '5', '='], '5')))

    def test_chaining_and_ans(self):
        self.assertEqual(self.enter('2+3='), '5')
        self.assertEqual(self.enter(['x²', '=']), '25')
        self.assertEqual(self.enter(['C', 'Ans', '+', '5', '=']), '30')
        self.enter(['sqrt', '='])
        self.assertTrue(self.calc.finished)
        self.assertFalse(self.calc.error)
        self.assertAlmostEqual(float(self.calc.answer), 30 ** 0.5, places=14)

    def test_precision(self):
        self.assertEqual(self.enter('0.1234567890123456789012345678='),
                         '0.1234567890123456789012345678')
        self.calc.clear()
        self.enter('2^100=')
        self.assertIn('e+30', self.calc.expression)
        self.enter('/2=')
        self.assertEqual(self.calc.answer, Decimal('6.338253001141147007483516025e+29'))
        self.calc.clear()
        self.enter('1/10000000000=')
        self.assertEqual(self.calc.expression, '1e-10')

    def test_errors(self):
        self.check_cases(((['sqrt', '-', '1', '='], 'Error de dominio'),
                          (['log', '0', '='], 'Error de dominio'),
                          (['tan', '9', '0', '='], 'Error de dominio'),
                          (['asin', '2', '='], 'Error de dominio'),
                          (['3', '.', '5', 'x!', '='], 'Error de dominio'),
                          (['0', '1/x', '='], 'División entre cero'),
                          ('0^-1=', 'División entre cero'),
                          ('(-2)^0.5=', 'Error de dominio'),
                          ('2^10001=', 'Resultado fuera de rango'),
                          (['1', '0', '0', '1', 'x!', '='], 'Resultado fuera de rango')))

    def test_radian_tangent_domain(self):
        self.calc.set_angle_mode('RAD')
        self.assertEqual(self.enter(['tan', 'π', '/', '2', '=']), 'Error de dominio')

    def test_edit_scientific_tokens(self):
        self.assertEqual(self.enter(['2', 'sin', '⌫']), '2 ×')
        self.assertEqual(self.enter(['π', '⌫']), '2 ×')
        self.assertEqual(self.enter(['pow10', '⌫', '3', '=']), '6')
        self.calc.clear()
        self.assertEqual(self.enter(['2', '*', 'e', '-', '3', '⌫', '4', '=']),
                         '1.436563656918090470720574942')

    def test_percent_and_sign_group(self):
        self.check_cases(((['(', '2', '+', '3', ')', '±', '='], '−5'),
                          (['(', '2', '+', '3', ')', '%', '='], '0.05'),
                          ('0=-2=', '−2')))

    def test_recover_from_error(self):
        self.enter(['sqrt', '-', '1', '='])
        self.assertEqual(self.enter(['⌫', '4', '±', '=']), '2')
        self.enter('/0=')
        self.assertEqual(self.enter(['cos', '0', '=']), '1')

    def test_reject_unsafe_ast(self):
        for expression in ('__import__("os")', 'sin(1, 2)', 'sin(x=1)',
                           '(1).__class__', '2**True', '[1]', 'foo', '1 << 2'):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                self.calc._evaluate(ast.parse(expression, mode='eval').body)

    def test_version(self):
        self.assertEqual(__version__, '0.2.0-alpha.3')


if __name__ == '__main__':
    unittest.main()
