"""Formato matemático y ajuste visual sin dependencias de GTK."""

import re

NUMBER = r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
TOKEN = re.compile(rf'{NUMBER}|[a-z][a-z0-9]*|[^\s]')
SCIENTIFIC = re.compile(r'([−-]?(?:\d+(?:\.\d*)?|\.\d+))[eE]([+-]?\d+)')
SUPERSCRIPT = str.maketrans('0123456789+-−', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻')
NAMES = {'pi': 'π', 'ans': 'Ans', 'sqrt': '√', 'cbrt': '∛',
         'asin': 'sin⁻¹', 'acos': 'cos⁻¹', 'atan': 'tan⁻¹'}
POSTFIX = {'sqr': '²', 'cube': '³', 'fact': '!'}


def _scientific(token):
    match = SCIENTIFIC.fullmatch(token)
    if not match:
        return None
    mantissa, exponent = match.groups()
    return mantissa.replace('-', '−') + ' × 10' + str(int(exponent)).translate(SUPERSCRIPT)


def format_expression(expression):
    tokens = TOKEN.findall(expression)
    if not tokens:
        return ''
    if (number := _scientific(expression)) is not None:
        return number

    def render(start, end):
        output = []
        i = start
        while i < end:
            token = tokens[i]
            previous = tokens[i - 1] if i > start else None
            if (i + 1 < end and tokens[i + 1] == '(' and
                    re.fullmatch(r'[a-z][a-z0-9]*', token)):
                depth = 1
                close = i + 2
                while close < end and depth:
                    if tokens[close] == '(':
                        depth += 1
                    elif tokens[close] == ')':
                        depth -= 1
                    if depth:
                        close += 1
                inner = render(i + 2, close)
                closed = depth == 0
                if closed and token in POSTFIX:
                    simple = close == i + 3 and (re.fullmatch(NUMBER, tokens[i + 2]) or
                                                 tokens[i + 2] in ('pi', 'e', 'ans'))
                    # Las bases compuestas conservan su agrupación.
                    if simple and not _scientific(tokens[i + 2]):
                        base = inner
                    elif (tokens[i + 2] == '(' and tokens[close - 1] == ')' and
                          _single_group(tokens[i + 2:close])):
                        base = inner
                    else:
                        base = f'({inner})'
                    value = base + POSTFIX[token]
                    if previous == '^' or (close + 1 < end and tokens[close + 1] == '^'):
                        value = f'({value})'
                    output.append(value)
                elif closed and token == 'inv':
                    value = f'1/({inner})'
                    output.append(value if i == start and close == end - 1 else f'({value})')
                elif token == 'abs':
                    output.append('|' + inner + ('|' if closed else ''))
                elif token in ('pow10', 'exp'):
                    base = '10' if token == 'pow10' else 'e'
                    if closed and re.fullmatch(r'[−+]?\d+', inner):
                        value = base + inner.translate(SUPERSCRIPT)
                        if previous == '^' or (close + 1 < end and tokens[close + 1] == '^'):
                            value = f'({value})'
                        output.append(value)
                    else:
                        value = base + '^(' + inner + (')' if closed else '')
                        if closed and (previous == '^' or (close + 1 < end and tokens[close + 1] == '^')):
                            value = f'({value})'
                        output.append(value)
                else:
                    output.append(NAMES.get(token, token) + '(' + inner + (')' if closed else ''))
                i = close + 1 if closed else end
                continue
            if token == '^':
                j = i + 1
                sign = ''
                if j < end and tokens[j] in ('+', '-'):
                    sign = tokens[j]
                    j += 1
                # Las potencias encadenadas mantienen el operador explícito.
                if (j < end and tokens[j].isdigit() and
                        (j + 1 == end or tokens[j + 1] != '^') and
                        not (i >= start + 2 and (tokens[i - 2] == '^' or
                             (i >= start + 3 and tokens[i - 2] in ('+', '-') and tokens[i - 3] == '^')))):
                    output.append((sign + tokens[j]).translate(SUPERSCRIPT))
                    i = j + 1
                    continue
            if token in '+-*/':
                symbol = {'+': '+', '-': '−', '*': '×', '/': '÷'}[token]
                unary = token in '+-' and (previous is None or previous in ('(', '+', '-', '*', '/', '^'))
                output.append(symbol if unary else f' {symbol} ')
            elif (number := _scientific(token)) is not None:
                output.append(f'({number})')
            else:
                output.append(NAMES.get(token, token))
            i += 1
        return ''.join(output).rstrip()

    return render(0, len(tokens))


def _single_group(tokens):
    depth = 0
    for index, token in enumerate(tokens):
        depth += (token == '(') - (token == ')')
        if depth == 0:
            return index == len(tokens) - 1
    return False


def fit_display(text, width, measure, *, result=False, minimum=0.55):
    """Ajusta por anchura medida y conserva el exponente al abreviar resultados."""
    if width <= 0 or measure(text, 1.0) <= width:
        return text, 1.0
    if measure(text, minimum) <= width:
        low, high = minimum, 1.0
        for _ in range(10):
            middle = (low + high) / 2
            if measure(text, middle) <= width:
                low = middle
            else:
                high = middle
        return text, low
    if result:
        mantissa, separator, exponent = text.partition(' × 10')
        suffix = separator + exponent
        for length in range(len(mantissa) - 1, 0, -1):
            prefix = mantissa[:length].rstrip('.')
            if prefix in ('', '−'):
                break
            candidate = prefix + '…' + suffix
            if measure(candidate, minimum) <= width:
                return candidate, minimum
        # En espacios muy reducidos se conserva el signo, la primera cifra y el exponente.
        leading = mantissa[:2] if mantissa.startswith('−') else mantissa[:1]
        candidate = leading + '…' + suffix
        low, high = 0.0, minimum
        for _ in range(10):
            middle = (low + high) / 2
            if measure(candidate, middle) <= width:
                low = middle
            else:
                high = middle
        if low > 0:
            return candidate, low
    return text, minimum
