"""Capy Calc: calculadora de escritorio para Ubuntu con GTK 4."""

import sys
from pathlib import Path

from calculator import Calculator, __version__
from desktop_integration import APP_ID, ICON_DIR, titlebar_layout
from display_format import fit_display

if __name__ == "__main__" and "--version" in sys.argv[1:]:
    print(f"Capy Calc {__version__}")
    raise SystemExit(0)

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk, Pango


class CapyCalc(Gtk.Application):
    BASIC_ROWS = (
        ("C", "⌫", "%", "÷"),
        ("7", "8", "9", "×"),
        ("4", "5", "6", "−"),
        ("1", "2", "3", "+"),
        ("±", "0", ".", "="),
    )
    # Etiqueta, entrada y descripción para cada capa científica.
    SCIENCE_ROWS = (
        (("sin", "sin", "Seno"), ("cos", "cos", "Coseno"), ("tan", "tan", "Tangente")),
        (("log", "log", "Logaritmo decimal"), ("ln", "ln", "Logaritmo natural"), ("√", "sqrt", "Raíz cuadrada")),
        (("x²", "x²", "Elevar al cuadrado"), ("xʸ", "^", "Potencia"), ("1/x", "1/x", "Inverso")),
        (("π", "pi", "Constante pi"), ("e", "e", "Número de Euler"), ("x!", "x!", "Factorial")),
        (("(", "(", "Abrir paréntesis"), (")", ")", "Cerrar paréntesis"), ("Ans", "ans", "Último resultado")),
    )
    SECONDARY_ROWS = (
        (("sin⁻¹", "asin", "Arcoseno"), ("cos⁻¹", "acos", "Arcocoseno"), ("tan⁻¹", "atan", "Arcotangente")),
        (("10ˣ", "pow10", "Potencia de diez"), ("eˣ", "exp", "Exponencial natural"), ("∛", "cbrt", "Raíz cúbica")),
        (("x³", "x³", "Elevar al cubo"), ("xʸ", "^", "Potencia"), ("|x|", "abs", "Valor absoluto")),
        SCIENCE_ROWS[3], SCIENCE_ROWS[4],
    )

    def __init__(self):
        super().__init__(application_id=APP_ID)
        self.calculator = Calculator()
        self.scientific = False
        self.science_buttons = []

    def do_activate(self):
        window = self.props.active_window
        if window:
            window.present()
            return

        provider = Gtk.CssProvider()
        provider.load_from_path(str(Path(__file__).with_name("style.css")))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        icon_theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
        icon_theme.add_search_path(str(ICON_DIR))
        Gtk.Window.set_default_icon_name(APP_ID)

        self.window = window = Gtk.ApplicationWindow(application=self)
        window.set_icon_name(APP_ID)
        window.set_title("Capy Calc")
        window.set_default_size(360, 570)
        window.set_resizable(False)

        header = Gtk.HeaderBar()
        layout = window.get_settings().get_property("gtk-decoration-layout")
        header.set_decoration_layout(titlebar_layout(layout))
        title = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
        icon = Gtk.Image.new_from_file(str(ICON_DIR / f"hicolor/32x32/apps/{APP_ID}.png"))
        icon.set_pixel_size(24)
        title.append(icon)
        title.append(Gtk.Label(label="Capy Calc"))
        header.set_title_widget(title)
        about = Gtk.Button.new_from_icon_name("help-about-symbolic")
        about.set_tooltip_text(f"Acerca de Capy Calc {__version__}")
        about.connect("clicked", self.show_about)
        header.pack_start(about)
        window.set_titlebar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        for edge in ("top", "bottom", "start", "end"):
            getattr(content, f"set_margin_{edge}")(20)

        modes = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, homogeneous=True)
        self.standard_button = Gtk.ToggleButton(label="Estándar")
        self.scientific_button = Gtk.ToggleButton(label="Científica")
        self.scientific_button.set_group(self.standard_button)
        self.standard_button.set_active(True)
        for button, scientific in ((self.standard_button, False), (self.scientific_button, True)):
            button.add_css_class("mode-key")
            button.connect("toggled", self.on_mode_changed, scientific)
            modes.append(button)
        content.append(modes)

        self.history_label = Gtk.Label(xalign=1)
        self.history_label.add_css_class("history")
        self.history_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.history_label.set_max_width_chars(1)
        content.append(self.history_label)

        self.display_label = Gtk.Label(label="0", xalign=1)
        self.display_label.add_css_class("display")
        self.display_label.set_ellipsize(Pango.EllipsizeMode.END)
        self.display_label.set_max_width_chars(1)
        self.display_label.set_selectable(True)
        content.append(self.display_label)
        self.display_width = 0
        self.display_label.add_tick_callback(self.on_display_tick)

        self.status_label = Gtk.Label(xalign=1, wrap=True)
        self.status_label.add_css_class("calc-status")
        self.status_label.set_visible(False)
        content.append(self.status_label)

        self.science_controls = Gtk.Box(spacing=6)
        self.deg_button = Gtk.ToggleButton(label="DEG")
        self.rad_button = Gtk.ToggleButton(label="RAD")
        self.rad_button.set_group(self.deg_button)
        self.deg_button.set_active(True)
        for button, angle in ((self.deg_button, "DEG"), (self.rad_button, "RAD")):
            button.add_css_class("mode-key")
            button.set_tooltip_text("Grados" if angle == "DEG" else "Radianes")
            button.connect("toggled", self.on_angle_changed, angle)
            self.science_controls.append(button)
        self.second_button = Gtk.ToggleButton(label="2nd")
        self.second_button.add_css_class("mode-key")
        self.second_button.set_tooltip_text("Funciones secundarias")
        self.second_button.connect("toggled", self.on_second_changed)
        spacer = Gtk.Box(hexpand=True)
        self.science_controls.append(spacer)
        self.science_controls.append(self.second_button)
        self.science_controls.set_visible(False)
        content.append(self.science_controls)

        keyboard_box = Gtk.Box(spacing=10, vexpand=True)
        self.science_grid = self.make_grid()
        for row_index, row in enumerate(self.SCIENCE_ROWS):
            for col_index, (label, key, tooltip) in enumerate(row):
                button = self.make_key(label, "science")
                button.set_tooltip_text(tooltip)
                button.connect("clicked", self.on_science_clicked, row_index, col_index)
                self.science_grid.attach(button, col_index, row_index, 1, 1)
                self.science_buttons.append((button, row_index, col_index))
        self.science_grid.set_visible(False)
        keyboard_box.append(self.science_grid)

        grid = self.make_grid()
        for row_index, row in enumerate(self.BASIC_ROWS):
            for col_index, symbol in enumerate(row):
                css_class = ("equals" if symbol == "=" else "operator" if symbol in "÷×−+"
                             else "utility" if symbol in ("C", "⌫", "%", "±") else None)
                button = self.make_key(symbol, css_class)
                button.connect("clicked", self.on_button_clicked, symbol)
                grid.attach(button, col_index, row_index, 1, 1)
        keyboard_box.append(grid)
        content.append(keyboard_box)
        window.set_child(content)

        keyboard = Gtk.EventControllerKey.new()
        keyboard.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keyboard.connect("key-pressed", self.on_key_pressed)
        window.add_controller(keyboard)
        window.present()

    @staticmethod
    def make_grid():
        grid = Gtk.Grid(row_spacing=10, column_spacing=10, row_homogeneous=True,
                        column_homogeneous=True, vexpand=True, hexpand=True)
        return grid

    @staticmethod
    def make_key(label, css_class=None):
        button = Gtk.Button(label=label)
        button.set_size_request(60, 56)
        button.add_css_class("calc-key")
        if css_class:
            button.add_css_class(css_class)
        return button

    def on_mode_changed(self, button, scientific):
        if not button.get_active():
            return
        self.scientific = scientific
        self.science_controls.set_visible(scientific)
        self.science_grid.set_visible(scientific)
        self.window.set_default_size(620 if scientific else 360, 620 if scientific else 570)
        self.refresh_display()

    def on_angle_changed(self, button, angle):
        if button.get_active():
            self.calculator.set_angle_mode(angle)

    def on_second_changed(self, button):
        rows = self.SECONDARY_ROWS if button.get_active() else self.SCIENCE_ROWS
        for key_button, row, col in self.science_buttons:
            label, _, tooltip = rows[row][col]
            key_button.set_label(label)
            key_button.set_tooltip_text(tooltip)

    def on_science_clicked(self, _button, row, col):
        rows = self.SECONDARY_ROWS if self.second_button.get_active() else self.SCIENCE_ROWS
        self.handle_input(rows[row][col][1])

    def show_about(self, _button):
        dialog = Gtk.AboutDialog(transient_for=self.window, modal=True,
                                 program_name="Capy Calc", version=__version__,
                                 comments="Calculadora estándar y científica")
        dialog.set_logo(Gdk.Texture.new_from_filename(str(ICON_DIR / "capy-calc-about.png")))
        dialog.present()

    def on_button_clicked(self, _button, symbol):
        self.handle_input({"×": "*", "÷": "/", "−": "-"}.get(symbol, symbol))

    def on_key_pressed(self, _controller, keyval, _keycode, state):
        name = Gdk.keyval_name(keyval)
        if state & Gdk.ModifierType.ALT_MASK:
            return False
        if state & Gdk.ModifierType.CONTROL_MASK:
            if name in ("1", "2"):
                (self.standard_button if name == "1" else self.scientific_button).set_active(True)
                return True
            if name in ("c", "C"):
                self.window.get_clipboard().set(self.calculator.expression)
                return True
            return False

        special = {
            "Return": "=", "KP_Enter": "=", "BackSpace": "⌫",
            "Escape": "C", "Delete": "C", "KP_Add": "+",
            "KP_Subtract": "-", "KP_Multiply": "*",
            "KP_Divide": "/", "KP_Decimal": ".", "KP_Separator": ",",
        }
        if name in special:
            self.handle_input("." if special[name] == "," else special[name])
            return True
        if name and name.startswith("KP_") and name[3:].isdigit():
            self.handle_input(name[3:])
            return True

        codepoint = Gdk.keyval_to_unicode(keyval)
        character = chr(codepoint) if codepoint else ""
        allowed = "0123456789+-*/%=.," + ("^()πe" if self.scientific else "")
        if character and character in allowed:
            self.handle_input("." if character == "," else character)
            return True
        return False

    def on_display_tick(self, label, _frame_clock):
        width = label.get_width()
        if width > 0 and width != self.display_width:
            self.fit_current_display(width)
        return True

    def fit_current_display(self, width):
        self.display_width = width
        full_text = self.calculator.display_expression
        result = self.calculator.finished
        label = self.display_label

        def attributes(scale):
            attrs = Pango.AttrList()
            attrs.insert(Pango.attr_scale_new(scale))
            return attrs

        def measure(text, scale):
            layout = label.create_pango_layout(text)
            layout.set_attributes(attributes(scale))
            return layout.get_pixel_size()[0]

        text, scale = fit_display(full_text, width, measure, result=result)
        label.set_ellipsize(Pango.EllipsizeMode.END if result else Pango.EllipsizeMode.START)
        label.set_attributes(attributes(scale))
        label.set_text(text)
        label.set_tooltip_text(full_text)

    def refresh_display(self):
        self.fit_current_display(self.display_label.get_width())
        self.history_label.set_text(self.calculator.history)
        self.history_label.set_tooltip_text(self.calculator.history or None)
        status = self.calculator.error or self.calculator.notice
        self.status_label.set_text(status)
        if self.calculator.error:
            self.status_label.add_css_class("calc-error")
        else:
            self.status_label.remove_css_class("calc-error")
        self.status_label.set_visible(bool(status))

    def handle_input(self, key):
        self.calculator.press(key)
        self.refresh_display()


if __name__ == "__main__":
    CapyCalc().run(None)
