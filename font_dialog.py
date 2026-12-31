# -*- coding: utf-8 -*-
"""
Reusable font picker (name, size, color) dialog for Scribus scripts.

The tkinter dialog offers:
  - a scrollable list of the fonts available in Scribus (scribus.getFontNames())
  - an editable sizes dropdown (6,8,10,12,14,16,18,20,24,30 pt)
  - a color picker (tkinter.colorchooser) plus an RGB/hex input field
  - a preview showing the selected font name, rendered with the chosen
    style, color and size

When OK is clicked, askFontSelection() returns a FontSelection object with
the fontName, color (hex "#RRGGBB") and size (float in points) fields.
When Cancel is clicked (or the window is closed), it returns None.

Usage from a script of this repository (in a sub-folder):

    import sys, os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from font_dialog import askFontSelection

    selection = askFontSelection()
    if selection is None:
        sys.exit(0)                    # cancelled by the user
    scribus.defineColorRGB("dialogColor", *selection.to_rgb())
    scribus.createCharStyle(name="myStyle", font=selection.fontName,
                            fontsize=selection.size)

To open the dialog as a modal window of an already running Tkinter
application (and run it inside that application's event loop), pass any
widget of it as parent: askFontSelection(parent=myFrame).

The preview uses Tk fonts (family name + bold/italic style inferred from the
Scribus name): if the family is not installed on the Tk side, the preview
falls back to the default font, but the returned name is always the Scribus
one.

Outside Scribus (standalone test): python3 font_dialog.py [selftest]
The font list then falls back to the families known to Tk.

Note: in Scribus 1.6, if the dialog does not show up, run the script in the
Scripter main interpreter (tkinter dialogs are already used successfully by
scripts of this repository, e.g. SetImagesPaths.py).
"""

import re
from dataclasses import dataclass

DEFAULT_SIZES = [6, 8, 10, 12, 14, 16, 18, 20, 24, 30]

# style words (EN/FR) recognized at the end of a Scribus font name,
# -> (bold, italic) ; the other words are part of the family name
_STYLE_TOKENS = {
    "bold": (True, False), "gras": (True, False), "black": (True, False),
    "heavy": (True, False), "semibold": (True, False), "extrabold": (True, False),
    "italic": (False, True), "italique": (False, True), "oblique": (False, True),
    "regular": (False, False), "normal": (False, False), "roman": (False, False),
    "book": (False, False), "medium": (False, False), "light": (False, False),
}


@dataclass
class FontSelection:
    """Dialog result: Scribus font name, hex color and size in points."""
    fontName: str
    color: str
    size: float

    def to_rgb(self):
        """Color as (red, green, blue) 0..255, for use with defineColorRGB."""
        return parse_color(self.color)


def _normalize(name):
    """Comparison key: lowercase, no spaces, no dashes, no accents."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def parse_color(text):
    """'#RRGGBB', 'RRGGBB' or 'r,g,b' -> (r,g,b) ; None when invalid."""
    if not text:
        return None
    text = text.strip()
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", text)
    if m:
        h = m.group(1)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"(\d{1,3})\s*[;,\s]\s*(\d{1,3})\s*[;,\s]\s*(\d{1,3})", text)
    if m:
        rgb = tuple(int(g) for g in m.groups())
        if all(v <= 255 for v in rgb):
            return rgb
    return None


def parse_size(text):
    """Size in points -> float ; None when invalid or <= 0."""
    try:
        size = float(str(text).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return size if size > 0 else None


def split_font_style(scribus_font):
    """'Arial Bold Italic' -> ('Arial', bold=True, italic=True)."""
    tokens = scribus_font.split()
    bold = italic = False
    while len(tokens) > 1 and tokens[-1].lower() in _STYLE_TOKENS:
        w, i = _STYLE_TOKENS[tokens[-1].lower()]
        bold, italic = bold or w, italic or i
        tokens.pop()
    return " ".join(tokens), bold, italic


def get_scribus_font_names():
    """Sorted list of the Scribus fonts, or Tk families outside Scribus (tests)."""
    try:
        import scribus
        fonts = scribus.getFontNames()
        if fonts:
            return sorted(fonts, key=str.lower)
    except Exception:
        pass
    import tkinter as tk
    import tkinter.font as tkfont
    root = tk._default_root or tk.Tk()
    return sorted(tkfont.families(root=root), key=str.lower)


class _FontDialog:
    """Picker window ; the instance keeps the result in .result."""

    def __init__(self, title="Sélection de police", initial_font=None, parent=None):
        import tkinter as tk
        from tkinter import ttk
        self.tk = tk
        self.result = None
        # with a parent, the dialog is a modal Toplevel of an existing Tk
        # application instead of a standalone root window
        self.owns_root = parent is None

        if self.owns_root:
            self.root = tk.Tk()
        else:
            self.root = tk.Toplevel(parent)
            self.root.transient(parent.winfo_toplevel())
        self.done = tk.BooleanVar(master=self.root, value=False)
        self.root.title(title)
        self.root.geometry("620x420")
        self.root.minsize(480, 320)

        import tkinter.font as tkfont
        self.tkfont = tkfont
        self.tk_families = {_normalize(f): f for f in tkfont.families(root=self.root)}

        self.fonts = get_scribus_font_names()
        self.color_rgb = (0, 0, 0)

        main = ttk.Frame(self.root, padding=8)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=0)
        main.rowconfigure(0, weight=1)

        # --- scrollable fonts list ---
        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        ttk.Label(left, text="Polices disponibles (Scribus) :").grid(
            row=0, column=0, sticky="w")
        self.listbox = tk.Listbox(left, exportselection=False)
        self.listbox.grid(row=1, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listbox.yview)
        scroll.grid(row=1, column=1, sticky="ns")
        self.listbox.configure(yscrollcommand=scroll.set)
        for name in self.fonts:
            self.listbox.insert("end", name)
        self.listbox.bind("<<ListboxSelect>>", lambda e: self.update_preview())
        self.listbox.bind("<Double-Button-1>", lambda e: self.on_ok())

        # --- options: size, color, preview ---
        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(1, weight=1)

        ttk.Label(right, text="Taille (pt) :").grid(row=0, column=0, sticky="w", pady=(0, 2))
        self.size_combo = ttk.Combobox(right, values=[str(s) for s in DEFAULT_SIZES])
        self.size_combo.grid(row=0, column=1, columnspan=2, sticky="ew", pady=(0, 8))
        self.size_combo.set(str(DEFAULT_SIZES[3]))
        self.size_combo.bind("<<ComboboxSelected>>", lambda e: self.update_preview())
        self.size_combo.bind("<KeyRelease>", lambda e: self.update_preview())
        self.size_combo.bind("<Return>", lambda e: self.on_ok())

        ttk.Label(right, text="Couleur :").grid(row=1, column=0, sticky="w", pady=(0, 2))
        self.color_entry = ttk.Entry(right)
        self.color_entry.grid(row=1, column=1, sticky="ew")
        self.color_entry.insert(0, "#000000")
        self.color_entry.bind("<KeyRelease>", lambda e: self.update_preview())
        self.color_btn = ttk.Button(right, text="Choisir…", width=9,
                                    command=self.pick_color)
        self.color_btn.grid(row=1, column=2, sticky="e", padx=(4, 0))

        self.swatch = tk.Canvas(right, width=28, height=18, highlightthickness=1,
                                highlightbackground="gray")
        self.swatch.grid(row=2, column=0, sticky="w", pady=(4, 8))

        ttk.Separator(right).grid(row=3, column=0, columnspan=3, sticky="ew", pady=4)
        ttk.Label(right, text="Aperçu de la sélection :").grid(
            row=4, column=0, columnspan=3, sticky="w")
        self.preview = ttk.Label(right, text="", anchor="center", wraplength=230,
                                 justify="center")
        self.preview.grid(row=5, column=0, columnspan=3, sticky="nsew")
        right.rowconfigure(5, weight=1)

        # --- buttons ---
        buttons = ttk.Frame(self.root)
        buttons.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(buttons, text="OK", command=self.on_ok,
                   default="active").pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Annuler", command=self.on_cancel).pack(side="right")

        self.root.bind("<Escape>", lambda e: self.on_cancel())
        self.root.bind("<Return>", lambda e: self.on_ok())
        self.root.protocol("WM_DELETE_WINDOW", self.on_cancel)

        # initial selection: the requested font when found, the first one otherwise
        idx = 0
        if initial_font:
            for i, name in enumerate(self.fonts):
                if _normalize(name) == _normalize(initial_font):
                    idx = i
                    break
        self.listbox.selection_set(idx)
        self.listbox.see(idx)
        if not self.owns_root:
            self.root.grab_set()  # modal within the calling application
        self.update_preview()

    # ------------------------------------------------------------------ helpers

    def selected_font_name(self):
        sel = self.listbox.curselection()
        return self.fonts[sel[0]] if sel else None

    def preview_font(self, scribus_font, size):
        """Tk font closest to the Scribus name (family + inferred style)."""
        family, bold, italic = split_font_style(scribus_font)
        for candidate in (scribus_font, family):
            match = self.tk_families.get(_normalize(candidate))
            if match:
                return self.tkfont.Font(family=match, size=int(size),
                                        weight="bold" if bold else "normal",
                                        slant="italic" if italic else "roman")
        return self.tkfont.Font(size=int(size),
                                weight="bold" if bold else "normal",
                                slant="italic" if italic else "roman")

    def pick_color(self):
        from tkinter import colorchooser
        rgb, hexa = colorchooser.askcolor(
            parent=self.root, title="Couleur de la police",
            initialcolor="#%02x%02x%02x" % self.color_rgb)
        if hexa:
            self.color_entry.delete(0, "end")
            self.color_entry.insert(0, hexa)
            self.update_preview()

    def update_preview(self):
        name = self.selected_font_name()
        size = parse_size(self.size_combo.get())
        rgb = parse_color(self.color_entry.get())
        if name:
            # show the font name in its own style/color/size ; the displayed
            # size is capped so that the window stays stable
            shown = min(size or 12.0, 48.0)
            self.preview.configure(
                text=name,
                font=self.preview_font(name, shown),
                foreground="#%02x%02x%02x" % rgb if rgb else "gray40")
        if rgb:
            self.color_rgb = rgb
            self.swatch.configure(background="#%02x%02x%02x" % rgb)

    # ------------------------------------------------------------------- actions

    def _destroy(self):
        """Destroy the window only once (Return + button can overlap)."""
        if self.root is None:
            return False
        root, self.root = self.root, None
        try:
            root.destroy()
        except self.tk.TclError:
            pass
        self.done.set(True)  # releases the caller waiting with wait_variable
        return True

    def on_ok(self):
        from tkinter import messagebox
        if self.root is None:
            return
        name = self.selected_font_name()
        size = parse_size(self.size_combo.get())
        rgb = parse_color(self.color_entry.get())
        errors = []
        if not name:
            errors.append("Aucune police sélectionnée.")
        if size is None:
            errors.append("Taille invalide : entrez un nombre de points > 0.")
        if rgb is None:
            errors.append("Couleur invalide : attendue en hexadécimal "
                          "(#RRGGBB) ou RVB (ex. 255,0,0).")
        if errors:
            messagebox.showerror("Sélection de police", "\n".join(errors),
                                 parent=self.root)
            return
        self.result = FontSelection(fontName=name,
                                    color="#%02x%02x%02x" % rgb,
                                    size=size)
        self._destroy()

    def on_cancel(self):
        if self._destroy():
            self.result = None


def askFontSelection(title="Sélection de police", initial_font=None, parent=None):
    """Opens the dialog ; returns FontSelection, or None when cancelled.

    With parent (any widget of an already running Tk application), the dialog
    opens as a modal window of this application and runs inside its event
    loop ; without parent, it creates its own window and event loop."""
    dialog = _FontDialog(title=title, initial_font=initial_font, parent=parent)
    if dialog.owns_root:
        dialog.root.mainloop()
    else:
        dialog.root.wait_variable(dialog.done)
    return dialog.result


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        # pure validations, without any window
        assert parse_color("#FF8000") == (255, 128, 0)
        assert parse_color("ff8000") == (255, 128, 0)
        assert parse_color("255,128,0") == (255, 128, 0)
        assert parse_color("bleu") is None
        assert parse_size("12") == 12.0
        assert parse_size("9,5") == 9.5
        assert parse_size("0") is None and parse_size("x") is None
        assert split_font_style("Arial Bold Italic") == ("Arial", True, True)
        assert split_font_style("Belle Allure GS Gras") == ("Belle Allure GS", True, False)
        assert split_font_style("Liberation Serif Regular") == ("Liberation Serif", False, False)
        # build + destroy the window, without mainloop
        dlg = _FontDialog()
        assert dlg.selected_font_name() in dlg.fonts
        dlg.update_preview()
        dlg.root.update_idletasks()
        dlg.on_cancel()
        # parent mode: modal Toplevel nested in another Tk application
        import tkinter as tk
        host = tk.Tk()
        dlg2 = _FontDialog(parent=host)
        assert isinstance(dlg2.root, tk.Toplevel)
        dlg2.on_ok()  # validates the pre-selected font
        assert dlg2.result is not None and dlg2.result.fontName in dlg2.fonts
        host.destroy()
        print("selftest OK (%d fonts)" % len(dlg.fonts))
    else:
        result = askFontSelection()
        print("Selection:", result)
