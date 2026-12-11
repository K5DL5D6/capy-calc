# Capy Calc

<img src="assets/icons/hicolor/scalable/apps/app.capycalc.desktop.svg" alt="Ícono de Capy Calc" width="96" height="96">

**Versión 0.2.0-alpha.3**

Calculadora de escritorio desarrollada con Python y GTK 4. Incluye modos estándar y científico en una misma ventana.

## Funciones

### Modo estándar

- Suma, resta, multiplicación y división con prioridad de operaciones.
- Números decimales, cambio de signo, porcentaje y borrado.
- Entrada mediante botones o teclado.
- Visualización de la operación anterior y su resultado.

### Modo científico

- Paréntesis, potencias, raíces cuadradas y cúbicas.
- Trigonometría directa e inversa: seno, coseno y tangente.
- Selector de grados (`DEG`) y radianes (`RAD`).
- Logaritmos decimal y natural, exponenciales, factorial, inverso y valor absoluto.
- Constantes π y e, y recuperación del último resultado mediante `Ans`.
- Botón `2nd` para acceder a funciones secundarias.
- Multiplicación implícita al introducir constantes, funciones o paréntesis contiguos.
- Notación matemática y científica automática, con tamaño de texto ajustado al ancho disponible.
- Mensajes de error para división entre cero, dominio, rango y expresiones no válidas.

## Requisitos

- Python 3.10 o superior.
- GTK 4 y bindings de PyGObject.

En Ubuntu/Debian:

```bash
sudo apt update
sudo apt install python3 python3-gi python3-gi-cairo gir1.2-gtk-4.0 hicolor-icon-theme
```

## Ejecutar

Desde la carpeta del proyecto:

```bash
python3 main.py
```

Consultar la versión:

```bash
python3 main.py --version
```

### Integración con el escritorio Linux

Para registrar Capy Calc en el menú de aplicaciones y permitir que el escritorio identifique su ícono, ejecuta desde la carpeta del proyecto:

```bash
python3 desktop_integration.py
```

El registro se realiza únicamente para el usuario actual, sin `sudo`. Si actualizas la aplicación o mueves la carpeta del proyecto, vuelve a ejecutar el comando para actualizar el acceso y los íconos. El aspecto del dock y la barra de tareas depende del entorno de escritorio.

## Uso del modo científico

Selecciona **Científica** en la parte superior. Los controles adicionales se muestran junto al teclado numérico sin borrar la expresión actual.

| Operación | Entrada mediante botones | Resultado |
|---|---|---|
| Prioridad de operaciones | `( 2 + 3 ) × 4 =` | `20` |
| Potencia | `2 xʸ 8 =` | `256` |
| Raíz cuadrada | `√ 8 1 ) =` | `9` |
| Seno (DEG) | `sin 3 0 ) =` | `0.5` |
| Seno (RAD) | `sin π ÷ 2 ) =` | `1` |
| Logaritmo decimal | `log 1 0 0 ) =` | `2` |
| Factorial | `5 x! =` | `120` |
| Reutilizar resultado | `C Ans + 1 =` | `121` tras el ejemplo anterior |

Las funciones como `sin`, `log` o `√` abren un paréntesis al pulsarlas. Las operaciones `x²`, `x³`, `1/x` y `x!` se aplican al último operando completo. Después de `=`, pulsar una función aplica esta al resultado mostrado. Los paréntesis pendientes se cierran automáticamente al calcular si la expresión termina en un operando.

El botón `2nd` alterna entre funciones principales y secundarias:

| Principal | Secundaria |
|---|---|
| sin, cos, tan | sin⁻¹, cos⁻¹, tan⁻¹ |
| log, ln, √ | 10ˣ, eˣ, ∛ |
| x², 1/x | x³, \|x\| |

El modo angular inicial es `DEG`. Cambiar entre estándar y científica conserva la expresión, el último resultado y el modo angular durante la sesión. `C` limpia la expresión y la operación anterior, pero no el valor de `Ans`. Al editar, se conserva la última operación resuelta hasta obtener otro resultado.

### Precisión y límites

El motor utiliza `Decimal` con 28 cifras significativas para las operaciones decimales y el módulo `math` para la trigonometría, cuyos resultados se redondean a 15 cifras significativas. Las expresiones se evalúan mediante una lista cerrada de nodos AST, sin utilizar `eval()`.

Se trabaja con números reales. El factorial admite enteros de 0 a 1000, las potencias admiten exponentes de valor absoluto hasta 10000 y las expresiones admiten hasta 240 caracteres internos. Los resultados fuera del rango admitido generan un error; valores extremadamente pequeños pueden redondearse a cero. El porcentaje conserva su significado de dividir el operando entre 100.

Los resultados extensos conservan las cifras iniciales y, en notación científica, el exponente. Durante la edición se prioriza el extremo derecho de la expresión. El texto completo está disponible al situar el puntero sobre la pantalla o mediante `Ctrl+C`, que copia la expresión interna sin abreviarla. El borrado de números en notación científica actúa sobre la mantisa, no sobre el exponente; las funciones de aplicación directa se deshacen con un solo borrado.

## Atajos de teclado

| Tecla | Acción |
|---|---|
| `0`–`9` | Introducir cifras |
| `+`, `-`, `*`, `/` | Operaciones |
| `.` o `,` | Separador decimal |
| `%` | Porcentaje |
| `Enter` o `=` | Calcular |
| `Backspace` | Borrar último elemento |
| `Esc` o `Supr` | Limpiar |
| `Ctrl+C` | Copiar la expresión o el resultado completo |
| `Ctrl+1` | Modo estándar |
| `Ctrl+2` | Modo científico |
| `^`, `(`, `)` | Potencia y paréntesis (modo científico) |
| `π`, `e` | Constantes (modo científico) |

## Pruebas

El motor de cálculo, los recursos gráficos y el registro de escritorio se pueden probar sin instalar GTK:

```bash
python3 -m unittest discover -s tests -v
```

## Historial de versiones

### v0.2.0-alpha.3

- Ajuste del texto según su ancho real.
- Representación matemática de funciones, potencias y operaciones.
- Corrección de potencias encadenadas desde resultados negativos, edición de mantisas y borrado de funciones de aplicación directa.
- Avisos de expresión incompleta y límite de caracteres, errores diferenciados y conservación de la última operación resuelta durante la edición.

### v0.2.0-alpha.2

- Se agrega identidad visual (icono)
- Registro opcional en el menú de aplicaciones de Linux.

### v0.2.0-alpha.1

- Integración del modo científico con selector de modo y panel expandible.
- Funciones científicas, selector angular y recuperación del último resultado.
- Mejoras de precisión, edición de expresiones y visualización de errores.
- Nuevas pruebas automatizadas para las operaciones científicas.

### v0.1.0-alpha.1

- Calculadora estándar con prioridad de operaciones, decimales, porcentaje y cambio de signo.
- Entrada mediante botones y teclado.
- Interfaz oscura y manejo de división entre cero.

## Licencia

Distribuido bajo la licencia MIT. Consulta el archivo [LICENSE](LICENSE).
