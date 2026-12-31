# -*- coding: utf-8 -*-
"""
Sélecteur réutilisable de police (nom, taille, couleur) pour scripts Scribus.

Boîte de dialogue tkinter offrant :
  - une liste scrollable des polices disponibles dans Scribus (scribus.getFontNames())
  - une liste déroulante éditable de tailles (6,8,10,12,14,16,18,20,24,30 pt)
  - un sélecteur de couleur (tkinter.colorchooser) doublé d'un champ de saisie RVB
  - un aperçu affichant le nom de la police sélectionnée, dans le style,
    la couleur et la taille choisis

Au clic sur OK, askFontSelection() retourne un objet FontSelection avec les
champs fontName, color (hexa "#RRGGBB") et size (flottant en points).
Au clic sur Annuler (ou fermeture de la fenêtre), elle retourne None.

Usage depuis un script du dépôt (dans un sous-dossier) :

    import sys, os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from font_dialog import askFontSelection

    selection = askFontSelection()
    if selection is None:
        sys.exit(0)                    # annulé par l'utilisateur
    scribus.defineColorRGB("dialogColor", *selection.to_rgb())
    scribus.createCharStyle(name="maStyle", font=selection.fontName,
                            fontsize=selection.size)

L'aperçu utilise les polices Tk (nom de famille + style gras/italique déduit
du nom Scribus) : si la famille n'est pas installée côté Tk, l'aperçu retombe
sur la police par défaut, mais c'est bien le nom Scribus qui est retourné.

Hors Scribus (test autonome) : python3 font_dialog.py [selftest]
La liste des polices retombe alors sur les familles connues de Tk.

Note : dans Scribus 1.6, si le dialogue ne s'affiche pas, exécuter le script
dans l'interpréteur principal du Scripter (les dialogues tkinter sont déjà
utilisés avec succès par des scripts du dépôt, ex. SetImagesPaths.py).
"""

import re
from dataclasses import dataclass

DEFAULT_SIZES = [6, 8, 10, 12, 14, 16, 18, 20, 24, 30]

# mots de style (EN/FR) reconnus en fin de nom de police Scribus,
# -> (gras, italique) ; les autres mots font partie du nom de famille
_STYLE_TOKENS = {
    "bold": (True, False), "gras": (True, False), "black": (True, False),
    "heavy": (True, False), "semibold": (True, False), "extrabold": (True, False),
    "italic": (False, True), "italique": (False, True), "oblique": (False, True),
    "regular": (False, False), "normal": (False, False), "roman": (False, False),
    "book": (False, False), "medium": (False, False), "light": (False, False),
}


@dataclass
class FontSelection:
    """Résultat du dialogue : police Scribus, couleur hexa et taille en points."""
    fontName: str
    color: str
    size: float

    def to_rgb(self):
        """Couleur au format (rouge, vert, bleu) 0..255, pour defineColorRGB."""
        return parse_color(self.color)


def _normalize(name):
    """Clé de comparaison : minuscules sans espaces, tirets ni accents simples."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def parse_color(text):
    """'#RRGGBB', 'RRGGBB' ou 'r,g,b' -> (r,g,b) ; None si invalide."""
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
    """Taille en points -> float ; None si invalide ou <= 0."""
    try:
        size = float(str(text).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return size if size > 0 else None


def split_font_style(scribus_font):
    """'Arial Bold Italic' -> ('Arial', gras=True, italique=True)."""
    tokens = scribus_font.split()
    bold = italic = False
    while len(tokens) > 1 and tokens[-1].lower() in _STYLE_TOKENS:
        w, i = _STYLE_TOKENS[tokens[-1].lower()]
        bold, italic = bold or w, italic or i
        tokens.pop()
    return " ".join(tokens), bold, italic


def get_scribus_font_names():
    """Liste triée des polices Scribus, ou familles Tk hors Scribus (tests)."""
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
    """Fenêtre du sélecteur ; l'instance garde le résultat en .result."""

    def __init__(self, title="Sélection de police", initial_font=None):
        import tkinter as tk
        from tkinter import ttk
        self.tk = tk
        self.result = None

        self.root = tk.Tk()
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

        # --- liste scrollable des polices ---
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

        # --- options : taille, couleur, aperçu ---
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

        # --- boutons ---
        buttons = ttk.Frame(self.root)
        buttons.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(buttons, text="OK", command=self.on_ok,
                   default="active").pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Annuler", command=self.on_cancel).pack(side="right")

        self.root.bind("<Escape>", lambda e: self.on_cancel())
        self.root.bind("<Return>", lambda e: self.on_ok())
        self.root.protocol("WM_DELETE_WINDOW", self.on_cancel)

        # sélection initiale : police demandée si trouvée, sinon la première
        idx = 0
        if initial_font:
            for i, name in enumerate(self.fonts):
                if _normalize(name) == _normalize(initial_font):
                    idx = i
                    break
        self.listbox.selection_set(idx)
        self.listbox.see(idx)
        self.update_preview()

    # ------------------------------------------------------------------ helpers

    def selected_font_name(self):
        sel = self.listbox.curselection()
        return self.fonts[sel[0]] if sel else None

    def preview_font(self, scribus_font, size):
        """Police Tk au plus proche du nom Scribus (famille + style déduit)."""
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
            # afficher le nom de la police dans son propre style/couleur/taille ;
            # la taille d'affichage est bornée pour garder la fenêtre stable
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
        """Détruit la fenêtre une seule fois (Retour + bouton peuvent se chevaucher)."""
        if self.root is None:
            return False
        root, self.root = self.root, None
        try:
            root.destroy()
        except self.tk.TclError:
            pass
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


def askFontSelection(title="Sélection de police", initial_font=None):
    """Ouvre la boîte de dialogue ; retourne FontSelection ou None (annulé)."""
    dialog = _FontDialog(title=title, initial_font=initial_font)
    dialog.root.mainloop()
    return dialog.result


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        # validations pures, sans fenêtre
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
        # construction + destruction de la fenêtre, sans mainloop
        dlg = _FontDialog()
        assert dlg.selected_font_name() in dlg.fonts
        dlg.update_preview()
        dlg.root.update_idletasks()
        dlg.on_cancel()
        print("selftest OK (%d polices)" % len(dlg.fonts))
    else:
        result = askFontSelection()
        print("Sélection :", result)
