#!/usr/bin/env python3
"""
Voxar OS - générateur des éléments graphiques.

Produit, dans files/system/usr/share :
  - plasma/desktoptheme/voxar-glass   thème Plasma "liquid glass" (dock, barre, popups, infobulles, indicateurs)
  - aurorae/themes/VoxarGlass         décoration de fenêtres avec feux tricolores façon macOS
  - icons/Voxar                       icônes d'applications façon macOS (hérite de Papirus-Dark)

Usage (depuis la racine du dépôt) :  python3 tools/voxar-art.py

Contraintes : le rendu SVG de Qt (QtSvg) ne gère ni les filtres ni les clipPath de
façon fiable. Tout est donc fait avec des formes pleines et des dégradés : c'est aussi
ce qui garde le rendu rapide.
"""
import math
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "files", "system", "usr", "share"))


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def f(v):
    """Nombre compact pour le SVG."""
    v = round(v, 3)
    return str(int(v)) if v == int(v) else str(v)


def col(c):
    r, g, b = c[:3]
    return "#%02x%02x%02x" % (r, g, b)


def alpha(c):
    return c[3] if len(c) > 3 else 1.0


# ---------------------------------------------------------------------------
#  Document SVG à éléments nommés (format attendu par KSvg::FrameSvg)
# ---------------------------------------------------------------------------
class Doc:
    def __init__(self):
        self.defs = []
        self.body = []
        self.x = 2
        self.y = 2
        self.row_h = 0
        self.width = 0
        self.n = 0

    def place(self, w, h):
        """Réserve une zone libre (les éléments ne se chevauchent jamais)."""
        if self.x + w > 1200:
            self.x = 2
            self.y += self.row_h + 4
            self.row_h = 0
        pos = (self.x, self.y)
        self.x += w + 4
        self.row_h = max(self.row_h, h)
        self.width = max(self.width, self.x)
        return pos

    def gid(self):
        self.n += 1
        return "g%d" % self.n

    def lin(self, stops, x1=0, y1=0, x2=0, y2=1):
        """Dégradé linéaire en coordonnées relatives à l'objet. stops = [(offset, couleur)]."""
        i = self.gid()
        s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (f(o), col(c), f(alpha(c))) for o, c in stops)
        self.defs.append('<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient>' % (i, f(x1), f(y1), f(x2), f(y2), s))
        return "url(#%s)" % i

    def rad(self, cx, cy, r, stops):
        """Dégradé radial en coordonnées absolues."""
        i = self.gid()
        s = "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (f(o), col(c), f(alpha(c))) for o, c in stops)
        self.defs.append('<radialGradient id="%s" gradientUnits="userSpaceOnUse" cx="%s" cy="%s" r="%s" fx="%s" fy="%s">%s</radialGradient>'
                         % (i, f(cx), f(cy), f(r), f(cx), f(cy), s))
        return "url(#%s)" % i

    def element(self, name, x, y, w, h, shapes):
        """Un élément = un groupe nommé + un rectangle invisible qui fixe sa taille exacte."""
        self.body.append('<g id="%s"><rect x="%s" y="%s" width="%s" height="%s" fill="none"/>%s</g>'
                         % (name, f(x), f(y), f(w), f(h), "".join(shapes)))

    def svg(self):
        h = self.y + self.row_h + 2
        w = self.width + 2
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
                '<defs>%s</defs>\n%s\n</svg>\n') % (w, h, w, h, "\n".join(self.defs), "\n".join(self.body))


def paint(c_or_url):
    """Attributs de remplissage pour une couleur (r,g,b[,a]) ou un url(#...)."""
    if isinstance(c_or_url, str):
        return 'fill="%s"' % c_or_url
    return 'fill="%s" fill-opacity="%s"' % (col(c_or_url), f(alpha(c_or_url)))


def rect(x, y, w, h, fill):
    return '<rect x="%s" y="%s" width="%s" height="%s" %s/>' % (f(x), f(y), f(w), f(h), paint(fill))


def path(d, fill, evenodd=False):
    return '<path d="%s" %s%s/>' % (d, paint(fill), ' fill-rule="evenodd"' if evenodd else "")


def corner_mapper(x0, y0, size_w, size_h, corner):
    """Écrit un coin en coordonnées 'haut-gauche' puis le reflète vers le bon coin."""
    fx = corner in ("tr", "br")
    fy = corner in ("bl", "br")

    def m(x, y):
        return "%s,%s" % (f(x0 + (size_w - x if fx else x)), f(y0 + (size_h - y if fy else y)))

    def pt(x, y):
        return (x0 + (size_w - x if fx else x), y0 + (size_h - y if fy else y))

    flip = fx != fy
    return m, pt, flip


def sweep(s, flip):
    return 1 - s if flip else s


# ---------------------------------------------------------------------------
#  Cadre "verre" en 9 morceaux (coins arrondis, liseré lumineux, masque, marges)
# ---------------------------------------------------------------------------
def glass_frame(doc, prefix, R, fill_top, fill_bot, rim_top, rim_bot, margins, E=4, mask=True, rim_w=1.0):
    p = prefix + "-" if prefix else ""
    fill_v = doc.lin([(0, fill_top), (1, fill_bot)])
    rim_v = doc.lin([(0, rim_top), (1, rim_bot)])

    def corner(name, which, fill, rim, solid=None):
        x, y = doc.place(R, R)
        m, _, fl = corner_mapper(x, y, R, R, which)
        s1 = sweep(1, fl)
        disc = "M%s A%s %s 0 0 %d %s L%s Z" % (m(0, R), f(R), f(R), s1, m(R, 0), m(R, R))
        if solid is not None:
            doc.element(name, x, y, R, R, [path(disc, solid)])
            return
        r2 = R - rim_w
        ring = "M%s A%s %s 0 0 %d %s L%s A%s %s 0 0 %d %s Z" % (
            m(0, R), f(R), f(R), s1, m(R, 0), m(R, rim_w), f(r2), f(r2), 1 - s1, m(rim_w, R))
        doc.element(name, x, y, R, R, [path(disc, fill), path(ring, rim)])

    def hedge(name, top, fill, rim, solid=None):
        x, y = doc.place(E, R)
        if solid is not None:
            doc.element(name, x, y, E, R, [rect(x, y, E, R, solid)])
            return
        ry = y if top else y + R - rim_w
        doc.element(name, x, y, E, R, [rect(x, y, E, R, fill), rect(x, ry, E, rim_w, rim)])

    def vedge(name, left, solid=None):
        x, y = doc.place(R, E)
        if solid is not None:
            doc.element(name, x, y, R, E, [rect(x, y, R, E, solid)])
            return
        rx = x if left else x + R - rim_w
        doc.element(name, x, y, R, E, [rect(x, y, R, E, fill_v), rect(rx, y, rim_w, E, rim_v)])

    def center(name, solid=None):
        x, y = doc.place(E, E)
        doc.element(name, x, y, E, E, [rect(x, y, E, E, solid if solid is not None else fill_v)])

    corner(p + "topleft", "tl", fill_top, rim_top)
    hedge(p + "top", True, fill_top, rim_top)
    corner(p + "topright", "tr", fill_top, rim_top)
    vedge(p + "left", True)
    center(p + "center")
    vedge(p + "right", False)
    corner(p + "bottomleft", "bl", fill_bot, rim_bot)
    hedge(p + "bottom", False, fill_bot, rim_bot)
    corner(p + "bottomright", "br", fill_bot, rim_bot)

    if mask:
        black = (0, 0, 0, 1)
        mp = "mask-" + p
        corner(mp + "topleft", "tl", None, None, black)
        hedge(mp + "top", True, None, None, black)
        corner(mp + "topright", "tr", None, None, black)
        vedge(mp + "left", True, black)
        center(mp + "center", black)
        vedge(mp + "right", False, black)
        corner(mp + "bottomleft", "bl", None, None, black)
        hedge(mp + "bottom", False, None, None, black)
        corner(mp + "bottomright", "br", None, None, black)

    hints(doc, p, margins)


def hints(doc, p, margins):
    t, l, r, b = margins
    for name, w, h in ((p + "hint-top-margin", 1, t), (p + "hint-left-margin", l, 1),
                       (p + "hint-right-margin", r, 1), (p + "hint-bottom-margin", 1, b)):
        x, y = doc.place(max(w, 1), max(h, 1))
        doc.element(name, x, y, max(w, 1), max(h, 1), [])


def shadow_stops(a):
    # Décroissance douce, proche d'une gaussienne
    return [(t, (0, 0, 0, a * math.exp(-4.2 * t * t) * (1 - t))) for t in (0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)]


def shadow_frame(doc, S, R, a, E=4):
    """Ombre portée en 9 morceaux, évidée sous la fenêtre (rien ne se voit à travers le verre)."""
    T = S + R
    for name, which in (("shadow-topleft", "tl"), ("shadow-topright", "tr"),
                        ("shadow-bottomleft", "bl"), ("shadow-bottomright", "br")):
        x, y = doc.place(T, T)
        m, pt, fl = corner_mapper(x, y, T, T, which)
        cx, cy = pt(T, T)
        stops = [(R / T * 0.999, (0, 0, 0, a))] + [(R / T + (1 - R / T) * o, c) for o, c in shadow_stops(a)]
        grad = doc.rad(cx, cy, T, stops)
        outer = "M%s L%s L%s L%s Z" % (m(0, 0), m(T, 0), m(T, T), m(0, T))
        hole = "M%s A%s %s 0 0 %d %s L%s Z" % (m(S, T), f(R), f(R), sweep(1, fl), m(T, S), m(T, T))
        doc.element(name, x, y, T, T, [path(outer + " " + hole, grad, evenodd=True)])
    for name, w, h, g in (("shadow-top", E, S, (0, 1, 0, 0)), ("shadow-bottom", E, S, (0, 0, 0, 1)),
                          ("shadow-left", S, E, (1, 0, 0, 0)), ("shadow-right", S, E, (0, 0, 1, 0))):
        x, y = doc.place(w, h)
        grad = doc.lin(shadow_stops(a), *g)
        doc.element(name, x, y, w, h, [rect(x, y, w, h, grad)])
    for name, w, h in (("shadow-hint-top-margin", 1, S), ("shadow-hint-bottom-margin", 1, S),
                       ("shadow-hint-left-margin", S, 1), ("shadow-hint-right-margin", S, 1)):
        x, y = doc.place(w, h)
        doc.element(name, x, y, w, h, [])


def stretch_hint(doc):
    x, y = doc.place(2, 2)
    doc.element("hint-stretch-borders", x, y, 2, 2, [])


# ---------------------------------------------------------------------------
#  Thème Plasma "Voxar Glass"
# ---------------------------------------------------------------------------
WHITE = (255, 255, 255)


def w(a):
    return WHITE + (a,)


def plasma_theme():
    base = "plasma/desktoptheme/voxar-glass/"

    # Dock + barre du haut : verre clair et très transparent (le flou/saturation KWin fait le reste)
    d = Doc()
    stretch_hint(d)
    glass_frame(d, "", R=22, fill_top=(58, 58, 68, 0.30), fill_bot=(30, 30, 38, 0.40),
                rim_top=w(0.30), rim_bot=w(0.10), margins=(2, 8, 8, 2))
    # écart du dock flottant par rapport au bord de l'écran
    hints(d, "floating-", (8, 8, 8, 10))
    for n in ("floating-center",):
        x, y = d.place(2, 2)
        d.element(n, x, y, 2, 2, [])
    # pas d'ombre sous le dock ni la barre : comme macOS, le verre suffit
    write(base + "widgets/panel-background.svg", d.svg())

    # Popups (menu d'applications, zone de notification, calendrier, notifications...)
    d = Doc()
    stretch_hint(d)
    glass_frame(d, "", R=16, fill_top=(40, 40, 48, 0.66), fill_bot=(24, 24, 30, 0.74),
                rim_top=w(0.24), rim_bot=w(0.07), margins=(8, 8, 8, 8))
    shadow_frame(d, S=26, R=16, a=0.42)
    write(base + "dialogs/background.svg", d.svg())

    # Infobulles
    d = Doc()
    stretch_hint(d)
    glass_frame(d, "", R=10, fill_top=(44, 44, 52, 0.78), fill_bot=(30, 30, 36, 0.84),
                rim_top=w(0.22), rim_bot=w(0.06), margins=(6, 8, 8, 6))
    shadow_frame(d, S=16, R=10, a=0.34)
    write(base + "widgets/tooltip.svg", d.svg())

    # Indicateurs des applis ouvertes dans le dock : petite pastille sous l'icône, façon macOS.
    # Astuce 9-morceaux : coins larges et transparents, la pastille vit dans le bord bas
    # (deux demi-cercles dans les coins + un segment au centre).
    d = Doc()
    stretch_hint(d)
    L, TOP, B, E = 24, 1, 7, 4
    states = {
        "": None,                       # lanceur (appli fermée) : rien
        "launcher-hover": w(0.22),
        "normal": w(0.55),
        "normal-hover": w(0.75),
        "hover": w(0.75),
        "focus": w(0.95),
        "focus-hover": w(1.0),
        "minimized": w(0.32),
        "minimized-hover": w(0.55),
        "attention": (255, 159, 10, 1.0),
        "attention-hover": (255, 179, 64, 1.0),
    }
    for prefix, c in states.items():
        p = prefix + "-" if prefix else ""
        y0, y1 = 2, 6          # pastille : 4 px de haut, 1 px du bas
        rr = (y1 - y0) / 2
        for part, (pw, ph) in (("topleft", (L, TOP)), ("top", (E, TOP)), ("topright", (L, TOP)),
                               ("left", (L, E)), ("center", (E, E)), ("right", (L, E))):
            x, y = d.place(pw, ph)
            d.element(p + part, x, y, pw, ph, [])
        x, y = d.place(L, B)
        d.element(p + "bottomleft", x, y, L, B, [] if c is None else [
            path("M%s,%s A%s %s 0 0 0 %s,%s Z" % (f(x + L), f(y + y0), f(rr), f(rr), f(x + L), f(y + y1)), c)])
        x, y = d.place(E, B)
        d.element(p + "bottom", x, y, E, B, [] if c is None else [rect(x, y + y0, E, y1 - y0, c)])
        x, y = d.place(L, B)
        d.element(p + "bottomright", x, y, L, B, [] if c is None else [
            path("M%s,%s A%s %s 0 0 1 %s,%s Z" % (f(x), f(y + y0), f(rr), f(rr), f(x), f(y + y1)), c)])
        hints(d, p, (1, 1, 1, 6))
    write(base + "widgets/tasks.svg", d.svg())

    plasma_widgets(base)


ACCENT = (109, 76, 245)


def acc(a):
    return ACCENT + (a,)


def plain_frame(doc, prefix, R, fill, rim=None, margins=(4, 4, 4, 4), rim_w=1.0, mask=False):
    """Cadre arrondi à couleur unie (+ liseré optionnel)."""
    glass_frame(doc, prefix, R=R, fill_top=fill, fill_bot=fill,
                rim_top=rim if rim else (0, 0, 0, 0), rim_bot=rim if rim else (0, 0, 0, 0),
                margins=margins, mask=mask, rim_w=rim_w)


def circle_el(doc, name, size, r, fill, ring=None, ring_w=1.0, shadow=None):
    x, y = doc.place(size, size)
    cx, cy = x + size / 2, y + size / 2
    shapes = []
    if shadow:
        shapes.append('<circle cx="%s" cy="%s" r="%s" %s/>' % (f(cx), f(cy + 0.8), f(r + 0.8), paint(shadow)))
    if fill:
        shapes.append('<circle cx="%s" cy="%s" r="%s" %s/>' % (f(cx), f(cy), f(r), paint(fill)))
    if ring:
        shapes.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="%s"/>'
                      % (f(cx), f(cy), f(r - ring_w / 2), col(ring), f(alpha(ring)), f(ring_w)))
    doc.element(name, x, y, size, size, shapes)


def blank(doc, name, w_, h_):
    x, y = doc.place(w_, h_)
    doc.element(name, x, y, w_, h_, [])


def plasma_widgets(base):
    """Composants des popups (son, réseau, presse-papier, calendrier, notifications, menu...)."""
    # Surlignage des éléments de liste (menus, listes des popups)
    d = Doc()
    stretch_hint(d)
    plain_frame(d, "normal", 8, (0, 0, 0, 0), margins=(4, 6, 6, 4))
    plain_frame(d, "hover", 8, w(0.09), margins=(4, 6, 6, 4))
    plain_frame(d, "selected", 8, acc(0.55), margins=(4, 6, 6, 4))
    plain_frame(d, "selected+hover", 8, acc(0.70), margins=(4, 6, 6, 4))
    write(base + "widgets/viewitem.svg", d.svg())

    # Éléments de liste "anciens" (listitem)
    d = Doc()
    stretch_hint(d)
    plain_frame(d, "normal", 8, (0, 0, 0, 0), margins=(4, 6, 6, 4))
    plain_frame(d, "hover", 8, w(0.09), margins=(4, 6, 6, 4))
    plain_frame(d, "pressed", 8, w(0.15), margins=(4, 6, 6, 4))
    plain_frame(d, "section", 8, (0, 0, 0, 0), margins=(4, 6, 6, 4))
    write(base + "widgets/listitem.svg", d.svg())

    # Champs de texte / recherche : capsule de verre, anneau violet au focus
    d = Doc()
    stretch_hint(d)
    plain_frame(d, "base", 10, w(0.08), rim=w(0.12), margins=(6, 10, 10, 6))
    plain_frame(d, "hover", 10, (0, 0, 0, 0), rim=w(0.24), margins=(6, 10, 10, 6))
    plain_frame(d, "focus", 10, (0, 0, 0, 0), rim=acc(0.95), rim_w=2.0, margins=(6, 10, 10, 6))
    plain_frame(d, "focusframe", 10, (0, 0, 0, 0), rim=acc(0.95), rim_w=2.0, margins=(6, 10, 10, 6))
    blank(d, "hint-focus-over-base", 2, 2)
    write(base + "widgets/lineedit.svg", d.svg())

    # Boutons : verre clair, boutons d'outils plats qui s'éclairent au survol
    d = Doc()
    stretch_hint(d)
    plain_frame(d, "normal", 9, w(0.11), rim=w(0.14), margins=(5, 10, 10, 5), mask=True)
    plain_frame(d, "pressed", 9, w(0.05), rim=w(0.10), margins=(5, 10, 10, 5))
    plain_frame(d, "hover", 9, w(0.06), rim=w(0.22), margins=(5, 10, 10, 5))
    plain_frame(d, "focus", 9, (0, 0, 0, 0), rim=acc(0.95), rim_w=2.0, margins=(5, 10, 10, 5))
    plain_frame(d, "toolbutton-hover", 9, w(0.10), margins=(5, 8, 8, 5))
    plain_frame(d, "toolbutton-pressed", 9, w(0.16), margins=(5, 8, 8, 5))
    plain_frame(d, "toolbutton-focus", 9, (0, 0, 0, 0), rim=acc(0.95), rim_w=2.0, margins=(5, 8, 8, 5))
    write(base + "widgets/button.svg", d.svg())

    # Curseurs (volume, luminosité...) : rail épais, partie active violette, bouton blanc
    d = Doc()
    plain_frame(d, "groove", 3, w(0.16), margins=(0, 0, 0, 0))
    plain_frame(d, "groove-highlight", 3, acc(1.0), margins=(0, 0, 0, 0))
    for o in ("horizontal", "vertical"):
        circle_el(d, o + "-slider-handle", 20, 9, (250, 250, 252, 1), ring=(0, 0, 0, 0.12), shadow=(0, 0, 0, 0.25))
        circle_el(d, o + "-slider-hover", 20, 9, (255, 255, 255, 1), ring=(0, 0, 0, 0.12), shadow=(0, 0, 0, 0.3))
        circle_el(d, o + "-slider-focus", 24, 11, None, ring=acc(0.9), ring_w=2.0)
        circle_el(d, o + "-slider-shadow", 26, 10.5, (0, 0, 0, 0.12))
    blank(d, "hint-handle-size", 20, 20)
    write(base + "widgets/slider.svg", d.svg())

    # Interrupteurs façon macOS : capsule violette quand actif, pastille blanche à l'intérieur
    d = Doc()
    stretch_hint(d)
    plain_frame(d, "active", 8, acc(1.0), margins=(0, 0, 0, 0))
    plain_frame(d, "inactive", 8, w(0.20), margins=(0, 0, 0, 0))
    blank(d, "hint-bar-size", 32, 16)
    circle_el(d, "handle", 16, 6.6, (255, 255, 255, 1), shadow=(0, 0, 0, 0.25))
    circle_el(d, "handle-hover", 16, 6.6, (255, 255, 255, 1), shadow=(0, 0, 0, 0.3))
    circle_el(d, "handle-pressed", 16, 6.6, (235, 235, 240, 1), shadow=(0, 0, 0, 0.3))
    circle_el(d, "handle-focus", 20, 9, None, ring=acc(0.9), ring_w=2.0)
    circle_el(d, "handle-shadow", 18, 7.8, (0, 0, 0, 0.10))
    write(base + "widgets/switch.svg", d.svg())

    # Onglets : segment clair arrondi (contrôle segmenté macOS)
    d = Doc()
    stretch_hint(d)
    for o in ("north", "south", "east", "west"):
        plain_frame(d, o + "-active-tab", 7, w(0.14), rim=w(0.10), margins=(4, 8, 8, 4))
    write(base + "widgets/tabbar.svg", d.svg())

    # Barres de défilement fines, sans rail, qui s'épaississent au survol
    d = Doc()
    for o in ("vertical", "horizontal"):
        plain_frame(d, "background-" + o, 3, (0, 0, 0, 0), margins=(0, 0, 0, 0))
    plain_frame(d, "slider", 3, w(0.30), margins=(0, 0, 0, 0))
    plain_frame(d, "mouseover-slider", 3, w(0.50), margins=(0, 0, 0, 0))
    blank(d, "hint-scrollbar-size", 6, 6)
    write(base + "widgets/scrollbar.svg", d.svg())

    # En-têtes / pieds des popups : simple filet de séparation, pas de bandeau
    d = Doc()
    stretch_hint(d)
    for prefix, line_at_bottom in (("header", True), ("footer", False)):
        R, E = 4, 4
        p = prefix + "-"
        for part, (pw, ph) in (("topleft", (R, R)), ("topright", (R, R)), ("left", (R, E)), ("center", (E, E)),
                               ("right", (R, E)), ("bottomleft", (R, R)), ("bottomright", (R, R))):
            blank(d, p + part, pw, ph)
        for part, bottom in (("top", False), ("bottom", True)):
            x, y = d.place(E, R)
            shapes = [rect(x, y + R - 1, E, 1, w(0.09))] if bottom == line_at_bottom else []
            d.element(p + part, x, y, E, R, shapes)
    hints(d, "", (6, 8, 8, 6))
    write(base + "widgets/plasmoidheading.svg", d.svg())


# ---------------------------------------------------------------------------
#  Décoration de fenêtres Aurorae "VoxarGlass" (feux tricolores)
# ---------------------------------------------------------------------------
TITLE_H = 32
PAD = 30          # marge réservée à l'ombre
RAD = 12          # rayon des coins hauts de la fenêtre
BORDER = 4


def aurorae_frame(doc, prefix, title_col, body_col, outline, shadow_a, maximized=False):
    p = prefix + "-"
    if maximized:
        for part, (pw, ph), c in (("topleft", (1, TITLE_H), title_col), ("top", (4, TITLE_H), title_col),
                                  ("topright", (1, TITLE_H), title_col), ("left", (1, 4), body_col),
                                  ("center", (4, 4), body_col), ("right", (1, 4), body_col),
                                  ("bottomleft", (1, 1), body_col), ("bottom", (4, 1), body_col),
                                  ("bottomright", (1, 1), body_col)):
            x, y = doc.place(pw, ph)
            doc.element(p + part, x, y, pw, ph, [rect(x, y, pw, ph, c)])
        return

    P, R, T, Bd = PAD, RAD, TITLE_H, BORDER
    CW = P + R             # largeur des coins / bords latéraux
    TH = P + T             # hauteur du haut (ombre + barre de titre)
    BH = P + Bd            # hauteur du bas (bordure + ombre)
    E = 4
    stops = shadow_stops(shadow_a)

    def sh_corner_top(name, which):
        x, y = doc.place(CW, TH)
        m, pt, fl = corner_mapper(x, y, CW, TH, which)
        cx, cy = pt(CW, P + R)
        grad = doc.rad(cx, cy, P + R, [(R / (P + R) * 0.999, (0, 0, 0, shadow_a))] +
                       [(R / (P + R) + (1 - R / (P + R)) * o, c) for o, c in stops])
        s1 = sweep(1, fl)
        # ombre : quart de couronne autour du coin arrondi + bande verticale le long de la barre de titre
        sh_round = "M%s L%s L%s L%s A%s %s 0 0 %d %s Z" % (m(0, P + R), m(0, 0), m(CW, 0), m(CW, P), f(R), f(R), 1 - s1, m(P, P + R))
        side = doc.lin(stops, *((1, 0, 0, 0) if which == "tl" else (0, 0, 1, 0)))
        sx = x if which == "tl" else x + CW - P
        shapes = [path(sh_round, grad), rect(sx, y + P + R, P, TH - P - R, side)]
        # barre de titre au coin arrondi
        body = "M%s L%s A%s %s 0 0 %d %s L%s L%s Z" % (m(P, TH), m(P, P + R), f(R), f(R), s1, m(P + R, P), m(CW, P), m(CW, TH))
        shapes.append(path(body, title_col))
        # liseré lumineux (arc + bord)
        r2 = R - 1
        ring = "M%s A%s %s 0 0 %d %s L%s A%s %s 0 0 %d %s Z" % (
            m(P, P + R), f(R), f(R), s1, m(P + R, P), m(P + R, P + 1), f(r2), f(r2), 1 - s1, m(P + 1, P + R))
        shapes.append(path(ring, outline))
        lx = x + P if which == "tl" else x + CW - P - 1
        shapes.append(rect(lx, y + P + R, 1, TH - P - R, outline))
        doc.element(name, x, y, CW, TH, shapes)

    def top_edge(name):
        x, y = doc.place(E, TH)
        doc.element(name, x, y, E, TH, [rect(x, y, E, P, doc.lin(stops, 0, 1, 0, 0)),
                                       rect(x, y + P, E, T, title_col), rect(x, y + P, E, 1, outline)])

    def side_edge(name, left):
        x, y = doc.place(CW, E)
        g = doc.lin(stops, *((1, 0, 0, 0) if left else (0, 0, 1, 0)))
        sx = x if left else x + CW - P
        bx = x + P if left else x
        lx = x + P if left else x + CW - P - 1
        doc.element(name, x, y, CW, E, [rect(sx, y, P, E, g), rect(bx, y, R, E, body_col), rect(lx, y, 1, E, outline)])

    def center(name):
        x, y = doc.place(E, E)
        doc.element(name, x, y, E, E, [rect(x, y, E, E, body_col)])

    def bottom_corner(name, which):
        x, y = doc.place(CW, BH)
        left = which == "bl"
        wx = x + P if left else x + CW - P          # bord extérieur de la fenêtre
        sx = x if left else x + CW - P               # bande d'ombre latérale
        bx = x + P if left else x                    # bordure basse de la fenêtre
        g_side = doc.lin(stops, *((1, 0, 0, 0) if left else (0, 0, 1, 0)))
        g_bot = doc.lin(stops, 0, 0, 0, 1)
        grad = doc.rad(wx, y + Bd, P, stops)
        shapes = [rect(sx, y, P, Bd, g_side),
                  rect(bx, y + Bd, R, P, g_bot),
                  rect(sx, y + Bd, P, P, grad),
                  rect(bx, y, R, Bd, body_col),
                  rect(wx if left else wx - 1, y, 1, Bd, outline),
                  rect(bx, y + Bd - 1, R, 1, outline)]
        doc.element(name, x, y, CW, BH, shapes)

    def bottom_edge(name):
        x, y = doc.place(E, BH)
        doc.element(name, x, y, E, BH, [rect(x, y, E, Bd, body_col), rect(x, y + Bd - 1, E, 1, outline),
                                       rect(x, y + Bd, E, P, doc.lin(stops, 0, 0, 0, 1))])

    sh_corner_top(p + "topleft", "tl")
    top_edge(p + "top")
    sh_corner_top(p + "topright", "tr")
    side_edge(p + "left", True)
    center(p + "center")
    side_edge(p + "right", False)
    bottom_corner(p + "bottomleft", "bl")
    bottom_edge(p + "bottom")
    bottom_corner(p + "bottomright", "br")


def aurorae_theme():
    base = "aurorae/themes/VoxarGlass/"
    title_active = (36, 36, 42, 1)       # = couleur "Header" de VoxarDark : se fond avec les barres d'outils
    title_inactive = (30, 30, 35, 1)
    body = (30, 30, 35, 1)
    d = Doc()
    aurorae_frame(d, "decoration", title_active, body, w(0.10), 0.42)
    aurorae_frame(d, "decoration-inactive", title_inactive, body, w(0.06), 0.22)
    aurorae_frame(d, "decoration-maximized", title_active, body, None, 0, maximized=True)
    aurorae_frame(d, "decoration-maximized-inactive", title_inactive, body, None, 0, maximized=True)
    write(base + "decoration.svg", d.svg())

    # Boutons : cercles 13 px dans une case de 16 px
    S = 16
    cx = cy = S / 2
    r = 6.5
    colors = {
        "close": ((255, 95, 87), (226, 70, 63)),
        "minimize": ((254, 188, 46), (222, 155, 22)),
        "maximize": ((40, 200, 64), (24, 166, 46)),
        "restore": ((40, 200, 64), (24, 166, 46)),
    }
    def glyph(kind, x, y):
        g = (0, 0, 0, 0.55)
        if kind == "close":
            k = 2.6
            return ['<path d="M%s,%s L%s,%s M%s,%s L%s,%s" stroke="#000000" stroke-opacity="0.55" stroke-width="1.3" stroke-linecap="round" fill="none"/>'
                    % (f(x + cx - k), f(y + cy - k), f(x + cx + k), f(y + cy + k), f(x + cx + k), f(y + cy - k), f(x + cx - k), f(y + cy + k))]
        if kind == "minimize":
            return [rect(x + cx - 3.4, y + cy - 0.65, 6.8, 1.3, g)]
        if kind == "maximize":
            return [path("M%s,%s L%s,%s L%s,%s Z" % (f(x + 4.9), f(y + 4.9), f(x + 9.3), f(y + 4.9), f(x + 4.9), f(y + 9.3)), g),
                    path("M%s,%s L%s,%s L%s,%s Z" % (f(x + 11.1), f(y + 11.1), f(x + 6.7), f(y + 11.1), f(x + 11.1), f(y + 6.7)), g)]
        # restore : flèches vers l'intérieur
        return [path("M%s,%s L%s,%s L%s,%s Z" % (f(x + 7.4), f(y + 7.4), f(x + 7.4), f(y + 3.9), f(x + 3.9), f(y + 7.4)), g),
                path("M%s,%s L%s,%s L%s,%s Z" % (f(x + 8.6), f(y + 8.6), f(x + 8.6), f(y + 12.1), f(x + 12.1), f(y + 8.6)), g)]

    for kind, (c_top, c_bot) in colors.items():
        d = Doc()

        def circle(doc, x, y, top, bot, ring_a=0.22, dim=1.0):
            top = tuple(int(v * dim) for v in top)
            bot = tuple(int(v * dim) for v in bot)
            fill = doc.lin([(0, top + (1,)), (1, bot + (1,))])
            return ['<circle cx="%s" cy="%s" r="%s" %s/>' % (f(x + cx), f(y + cy), f(r), paint(fill)),
                    '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#000000" stroke-opacity="%s" stroke-width="0.6"/>'
                    % (f(x + cx), f(y + cy), f(r - 0.3), f(ring_a))]

        gray_t, gray_b = (78, 78, 86), (64, 64, 72)
        variants = {
            "active": lambda x, y: circle(d, x, y, c_top, c_bot),
            "hover": lambda x, y: circle(d, x, y, c_top, c_bot) + glyph(kind, x, y),
            "pressed": lambda x, y: circle(d, x, y, c_top, c_bot, dim=0.78) + glyph(kind, x, y),
            "inactive": lambda x, y: circle(d, x, y, gray_t, gray_b, ring_a=0.3),
            "hover-inactive": lambda x, y: circle(d, x, y, c_top, c_bot) + glyph(kind, x, y),
            "pressed-inactive": lambda x, y: circle(d, x, y, c_top, c_bot, dim=0.78) + glyph(kind, x, y),
            "deactivated": lambda x, y: circle(d, x, y, gray_t, gray_b, ring_a=0.3),
            "deactivated-inactive": lambda x, y: circle(d, x, y, gray_t, gray_b, ring_a=0.3),
        }
        for v, fn in variants.items():
            x, y = d.place(S, S)
            d.element(v + "-center", x, y, S, S, fn(x, y))
        write(base + kind + ".svg", d.svg())

    write(base + "VoxarGlassrc", """[General]
ActiveTextColor=230,230,235
InactiveTextColor=124,124,133
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation=120
ButtonGroupHover=true
DecorationPosition=0

[Layout]
BorderLeft=%(b)d
BorderRight=%(b)d
BorderBottom=%(b)d
TitleEdgeTop=0
TitleEdgeBottom=0
TitleEdgeLeft=12
TitleEdgeRight=12
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=0
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=12
TitleBorderLeft=10
TitleBorderRight=10
TitleHeight=%(t)d
ButtonWidth=16
ButtonHeight=16
ButtonSpacing=4
ButtonMarginTop=%(bm)d
ButtonMarginTopMaximized=%(bm)d
ExplicitButtonSpacer=8
PaddingTop=%(p)d
PaddingBottom=%(p)d
PaddingLeft=%(p)d
PaddingRight=%(p)d
""" % {"b": BORDER, "t": TITLE_H, "bm": (TITLE_H - 16) // 2, "p": PAD})

    write(base + "metadata.desktop", """[Desktop Entry]
Name=Voxar Glass
Comment=Décoration de fenêtres de Voxar OS, boutons façon macOS
X-KDE-PluginInfo-Author=Voxar OS
X-KDE-PluginInfo-Name=VoxarGlass
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=GPL-2.0-or-later
""")


# ---------------------------------------------------------------------------
#  Icônes façon macOS
# ---------------------------------------------------------------------------
def squircle(cx=64, cy=64, a=56, n=5.0, steps=96):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        x = cx + a * math.copysign(abs(c) ** (2 / n), c)
        y = cy + a * math.copysign(abs(s) ** (2 / n), s)
        pts.append("%s,%s" % (f(x), f(y)))
    return "M" + " L".join(pts) + " Z"


SQ = squircle()
SQ_SHADOW = squircle(cy=65.5, a=56.5)
SQ_RIM = squircle(a=55.4)


class Icon:
    def __init__(self, top, bot):
        self.defs = []
        self.n = 0
        self.parts = []
        if top is not None:
            self.parts.append('<path d="%s" fill="#000000" fill-opacity="0.22"/>' % SQ_SHADOW)
            self.parts.append('<path d="%s" fill="%s"/>' % (SQ, self.lin(top, bot)))

    def gid(self):
        self.n += 1
        return "i%d" % self.n

    def lin(self, top, bot, x1=0, y1=0, x2=0, y2=1):
        i = self.gid()
        self.defs.append('<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s">'
                         '<stop offset="0" stop-color="%s" stop-opacity="%s"/><stop offset="1" stop-color="%s" stop-opacity="%s"/>'
                         '</linearGradient>' % (i, f(x1), f(y1), f(x2), f(y2), col(top), f(alpha(top)), col(bot), f(alpha(bot))))
        return "url(#%s)" % i

    def add(self, s):
        self.parts.append(s)
        return self

    def finish(self, glass=True):
        if glass:
            # reflet "liquid glass" : voile clair en haut + liseré lumineux
            self.parts.append('<path d="%s" fill="%s"/>' % (SQ, self.lin(w(0.22), w(0.0), 0, 0, 0, 0.55)))
            self.parts.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.4"/>' % (SQ_RIM, self.lin(w(0.55), w(0.06))))
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">\n'
                '<defs>%s</defs>\n%s\n</svg>\n') % ("".join(self.defs), "\n".join(self.parts))


def rrect(x, y, wd, ht, r, fill, extra=""):
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"%s/>' % (f(x), f(y), f(wd), f(ht), f(r), fill, extra)


def icon_voxar():
    i = Icon((150, 120, 255), (88, 48, 228))
    i.add('<path d="M40,42 L64,90 L88,42" fill="none" stroke="#ffffff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>')
    return i.finish()


def icon_voxar_menu():
    # logo de la barre du haut : marque blanche seule, comme le menu Pomme
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">\n'
            '<path d="M30,30 L64,100 L98,30" fill="none" stroke="#ffffff" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>\n</svg>\n')


def icon_launchpad():
    i = Icon((70, 70, 82), (30, 30, 38))
    palette = [(255, 95, 87), (255, 159, 10), (255, 214, 10), (48, 209, 88), (100, 210, 255),
               (10, 132, 255), (94, 92, 230), (191, 90, 242), (255, 55, 95)]
    for k, c in enumerate(palette):
        x = 31 + (k % 3) * 24
        y = 31 + (k // 3) * 24
        lighter = tuple(min(255, int(v * 1.18 + 20)) for v in c)
        i.add(rrect(x, y, 18, 18, 5.5, i.lin(lighter, c)))
    return i.finish()


def icon_files():
    i = Icon((110, 205, 255), (10, 122, 255))
    i.add('<path d="M30,44 a6,6 0 0 1 6,-6 h18 l7,7 h31 a6,6 0 0 1 6,6 v4 h-68 z" fill="#ffffff" fill-opacity="0.75"/>')
    i.add(rrect(30, 52, 68, 42, 7, i.lin((255, 255, 255), (214, 236, 255))))
    i.add(rrect(30, 52, 68, 3, 1.5, "#ffffff", ' fill-opacity="0.9"'))
    return i.finish()


def icon_terminal():
    i = Icon((64, 64, 72), (20, 20, 24))
    i.add(rrect(22, 26, 84, 76, 10, "#0b0b0e", ' fill-opacity="0.55"'))
    i.add('<path d="M36,48 L52,62 L36,76" fill="none" stroke="#e9e9ee" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    i.add(rrect(58, 74, 30, 6.5, 3.2, "#32d74b"))
    return i.finish()


def gear_path(cx, cy, r_out, r_in, teeth, hole):
    pts = []
    for k in range(teeth * 4):
        ang = 2 * math.pi * k / (teeth * 4) - math.pi / 2
        rr = r_out if k % 4 in (1, 2) else r_in
        pts.append("%s,%s" % (f(cx + rr * math.cos(ang)), f(cy + rr * math.sin(ang))))
    d = "M" + " L".join(pts) + " Z"
    d += " M%s,%s a%s,%s 0 1 0 %s,0 a%s,%s 0 1 0 %s,0 Z" % (f(cx - hole), f(cy), f(hole), f(hole), f(2 * hole), f(hole), f(hole), f(-2 * hole))
    return d


def icon_settings():
    i = Icon((150, 150, 160), (84, 84, 94))
    i.add('<circle cx="64" cy="64" r="40" fill="#2c2c32" fill-opacity="0.35"/>')
    i.add('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (gear_path(64, 64, 36, 29, 12, 11), i.lin((250, 250, 252), (196, 196, 204))))
    i.add('<circle cx="64" cy="64" r="19" fill="none" stroke="#8e8e96" stroke-width="3"/>')
    return i.finish()


def icon_discover():
    i = Icon((120, 150, 255), (52, 82, 235))
    i.add('<path d="M50,50 v-6 a14,14 0 0 1 28,0 v6" fill="none" stroke="#ffffff" stroke-width="6" stroke-linecap="round"/>')
    i.add('<path d="M36,50 h56 l-4,40 a8,8 0 0 1 -8,7 h-32 a8,8 0 0 1 -8,-7 z" fill="%s"/>' % i.lin((255, 255, 255), (222, 230, 255)))
    i.add('<path d="M54,66 a10,10 0 0 0 20,0" fill="none" stroke="#4a6cf0" stroke-width="5" stroke-linecap="round"/>')
    return i.finish()




def icon_document():
    i = Icon((255, 120, 104), (222, 50, 40))
    i.add('<path d="M38,24 h36 l18,18 v58 a6,6 0 0 1 -6,6 h-48 a6,6 0 0 1 -6,-6 v-70 a6,6 0 0 1 6,-6 z" fill="%s"/>' % i.lin((255, 255, 255), (236, 236, 240)))
    i.add('<path d="M74,24 v14 a4,4 0 0 0 4,4 h14 z" fill="#d6d6dc"/>')
    for k, wd in enumerate((40, 44, 34, 42)):
        i.add(rrect(42, 54 + k * 10, wd, 3.4, 1.7, "#b8b8c0"))
    return i.finish()


def icon_archive():
    i = Icon((222, 170, 112), (168, 112, 56))
    i.add(rrect(26, 40, 76, 58, 8, i.lin((246, 214, 170), (214, 170, 116))))
    i.add(rrect(22, 30, 84, 18, 6, i.lin((255, 232, 200), (232, 196, 146))))
    i.add(rrect(58, 30, 12, 68, 2, "#8a5a2b", ' fill-opacity="0.85"'))
    for k in range(5):
        i.add(rrect(60, 52 + k * 8, 8, 3, 1.5, "#f2d2a6"))
    return i.finish()


def icon_calculator():
    i = Icon((70, 70, 76), (28, 28, 32))
    i.add(rrect(28, 24, 72, 20, 6, "#000000", ' fill-opacity="0.35"'))
    i.add(rrect(66, 31, 26, 6, 3, "#e9e9ee"))
    for row in range(3):
        for c in range(4):
            x = 30 + c * 18
            y = 54 + row * 18
            fill = "#ff9f0a" if c == 3 else ("#a5a5ad" if row == 0 else "#5a5a62")
            i.add('<circle cx="%s" cy="%s" r="7" fill="%s"/>' % (f(x + 7), f(y + 7), fill))
    return i.finish()


def icon_screenshot():
    i = Icon((150, 150, 160), (72, 72, 80))
    k = '<path d="%s" fill="none" stroke="#ffffff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    for d in ("M28,46 V34 a6,6 0 0 1 6,-6 H46", "M82,28 H94 a6,6 0 0 1 6,6 V46",
              "M100,82 V94 a6,6 0 0 1 -6,6 H82", "M46,100 H34 a6,6 0 0 1 -6,-6 V82"):
        i.add(k % d)
    i.add('<circle cx="64" cy="64" r="17" fill="#1c1c22"/>')
    i.add('<circle cx="64" cy="64" r="11" fill="%s"/>' % i.lin((100, 210, 255), (10, 100, 220)))
    i.add('<circle cx="60" cy="60" r="3.5" fill="#ffffff" fill-opacity="0.8"/>')
    return i.finish()


def icon_monitor():
    i = Icon((50, 50, 56), (16, 16, 20))
    for k in range(4):
        i.add(rrect(24, 36 + k * 16, 80, 1.5, 0.7, "#ffffff", ' fill-opacity="0.12"'))
    i.add('<path d="M24,84 L40,76 L52,82 L64,52 L76,70 L88,44 L104,58" fill="none" stroke="#32d74b" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    i.add('<path d="M24,84 L40,76 L52,82 L64,52 L76,70 L88,44 L104,58 V100 H24 Z" fill="%s"/>' % i.lin((50, 215, 75, 0.35), (50, 215, 75, 0.0)))
    return i.finish()


def icon_trash(full):
    i = Icon(None, None)
    body = i.lin((236, 236, 242, 0.95), (170, 170, 180, 0.95))
    i.add('<ellipse cx="64" cy="112" rx="34" ry="5" fill="#000000" fill-opacity="0.25"/>')
    if full:
        i.add('<path d="M44,30 L60,14 L78,22 L70,40 Z" fill="#ffffff"/>')
        i.add('<path d="M64,34 L84,20 L94,34 L78,42 Z" fill="#dfe9ff"/>')
        i.add('<path d="M38,36 L50,22 L62,30 L52,42 Z" fill="#f4f4f6"/>')
    i.add('<path d="M28,34 h72 l-7,72 a8,8 0 0 1 -8,7 h-42 a8,8 0 0 1 -8,-7 z" fill="%s"/>' % body)
    for k in range(7):
        x = 40 + k * 8
        i.add('<path d="M%s,44 L%s,104" stroke="#6e6e78" stroke-opacity="0.45" stroke-width="2.4" stroke-linecap="round"/>' % (f(x), f(x + (k - 3) * 0.9)))
    i.add('<ellipse cx="64" cy="34" rx="37" ry="6" fill="%s"/>' % i.lin((255, 255, 255), (200, 200, 210)))
    i.add('<ellipse cx="64" cy="34" rx="31" ry="3.5" fill="#55555f" fill-opacity="0.55"/>')
    return i.finish(glass=False)


def icons():
    base = "icons/Voxar/"
    # le paysage de la visionneuse est dessiné en plein cadre : on le découpe proprement
    # en le peignant à l'intérieur de la forme via un chemin unique (forme ∩ paysage approximée)
    photos = Icon((120, 200, 255), (196, 170, 255))
    photos.add('<circle cx="84" cy="44" r="10" fill="#ffd60a"/>')
    hills = squircle_clip_hills(photos)
    for h in hills:
        photos.add(h)
    apps = {
        "voxar-start": icon_voxar(),
        "voxar-launchpad": icon_launchpad(),
        "system-file-manager": icon_files(),
        "utilities-terminal": icon_terminal(),
        "preferences-system": icon_settings(),
        "plasmadiscover": icon_discover(),
        "accessories-text-editor": icon_editor_clean(),
        "gwenview": photos.finish(),
        "okular": icon_document(),
        "ark": icon_archive(),
        "accessories-calculator": icon_calculator(),
        "spectacle": icon_screenshot(),
        "utilities-system-monitor": icon_monitor(),
        "filelight": icon_disk_usage(),
        "hwinfo": icon_sysinfo(),
        "kdeconnect": icon_phone_link(),
        "partitionmanager": icon_disk_utility(),
    }
    for name, svg in apps.items():
        write(base + "scalable/apps/%s.svg" % name, svg)
    write(base + "scalable/apps/voxar-menu.svg", icon_voxar_menu())
    # logos aussi dans hicolor : visibles même si l'utilisateur change de thème d'icônes
    for name in ("voxar-start", "voxar-launchpad"):
        write("icons/hicolor/scalable/apps/%s.svg" % name, apps[name])
    write("icons/hicolor/scalable/apps/voxar-menu.svg", icon_voxar_menu())
    # même logo pour l'écran de démarrage (splash)
    write("plasma/look-and-feel/org.voxar.desktop/contents/splash/images/voxar.svg", icon_voxar_menu())
    write(base + "scalable/places/user-trash.svg", icon_trash(False))
    write(base + "scalable/places/user-trash-full.svg", icon_trash(True))

    aliases = {
        "system-file-manager": ["org.kde.dolphin"],
        "utilities-terminal": ["org.kde.konsole", "konsole"],
        "preferences-system": ["systemsettings", "org.kde.systemsettings"],
        "plasmadiscover": ["org.kde.discover"],
        "accessories-text-editor": ["kate", "org.kde.kate", "kwrite", "org.kde.kwrite"],
        "gwenview": ["org.kde.gwenview"],
        "okular": ["org.kde.okular"],
        "ark": ["org.kde.ark"],
        "accessories-calculator": ["kcalc", "org.kde.kcalc"],
        "spectacle": ["org.kde.spectacle"],
        "utilities-system-monitor": ["org.kde.plasma-systemmonitor", "ksysguard"],
        "filelight": ["org.kde.filelight"],
        "hwinfo": ["org.kde.kinfocenter", "kinfocenter"],
        "kdeconnect": ["org.kde.kdeconnect.app", "kdeconnect-app"],
        "partitionmanager": ["org.kde.partitionmanager"],
    }
    apps_dir = os.path.join(ROOT, base, "scalable/apps")
    for target, names in aliases.items():
        for n in names:
            link = os.path.join(apps_dir, n + ".svg")
            if os.path.lexists(link):
                os.remove(link)
            os.symlink(target + ".svg", link)

    write(base + "index.theme", """[Icon Theme]
Name=Voxar
Comment=Icônes de Voxar OS (style macOS), complétées par Papirus
Inherits=Papirus-Dark,breeze-dark,hicolor
Example=system-file-manager
DisplayDepth=32
Directories=scalable/apps,scalable/places

[scalable/apps]
Size=128
MinSize=8
MaxSize=512
Context=Applications
Type=Scalable

[scalable/places]
Size=128
MinSize=8
MaxSize=512
Context=Places
Type=Scalable
""")


def squircle_clip_hills(icon):
    """Collines de la visionneuse d'images, limitées à la forme de l'icône (sans clipPath)."""
    out = []
    for (pts, top, bot) in (
        ([(8, 96), (44, 58), (66, 80), (80, 66), (120, 104)], (60, 205, 95), (30, 140, 60)),
        ([(8, 106), (36, 82), (62, 100), (92, 84), (120, 110)], (36, 160, 72), (20, 110, 48)),
    ):
        # on échantillonne la ligne de crête puis on suit le bord bas de la forme
        crest = []
        for k in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[k], pts[k + 1]
            for s in range(12):
                t = s / 12
                crest.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
        crest.append(pts[-1])
        poly = []
        for x, y in crest:
            # limite haute/basse de la forme à cette abscisse
            u = abs((x - 64) / 56)
            if u >= 1:
                continue
            half = 56 * (1 - u ** 5) ** (1 / 5)
            y = max(y, 64 - half)
            y = min(y, 64 + half)
            poly.append((x, y))
        # bord bas de la forme, de droite à gauche
        bottom = []
        for k in range(48, -1, -1):
            x = 8 + 112 * k / 48
            u = abs((x - 64) / 56)
            half = 56 * (1 - min(u, 1) ** 5) ** (1 / 5)
            bottom.append((x, 64 + half))
        allp = poly + bottom
        d = "M" + " L".join("%s,%s" % (f(x), f(y)) for x, y in allp) + " Z"
        out.append('<path d="%s" fill="%s"/>' % (d, icon.lin(top, bot)))
    return out


def icon_disk_usage():
    i = Icon((64, 64, 72), (24, 24, 30))
    segs = [(0.30, "#0a84ff"), (0.22, "#30d158"), (0.18, "#ff9f0a"), (0.14, "#bf5af2"), (0.16, "#ff375f")]
    r, c = 30, 2 * math.pi * 30
    start = 0.0
    for frac, color in segs:
        i.add('<circle cx="64" cy="64" r="%s" fill="none" stroke="%s" stroke-width="16" stroke-dasharray="%s %s" '
              'stroke-dashoffset="%s" transform="rotate(-90 64 64)"/>' % (r, color, f(frac * c - 2), f(c), f(-start * c)))
        start += frac
    i.add('<circle cx="64" cy="64" r="18" fill="#1c1c22"/>')
    return i.finish()


def icon_sysinfo():
    i = Icon((120, 130, 150), (60, 66, 82))
    i.add(rrect(38, 38, 52, 52, 8, i.lin((236, 238, 244), (196, 200, 212))))
    for k in range(4):
        for side in ((30, 44 + k * 12, 8, 4), (90, 44 + k * 12, 8, 4), (44 + k * 12, 30, 4, 8), (44 + k * 12, 90, 4, 8)):
            i.add(rrect(*side, 1.5, "#e6e8ee"))
    i.add(rrect(50, 50, 28, 28, 5, "#3a3f52"))
    i.add('<text x="64" y="72" font-family="Inter, sans-serif" font-size="20" font-weight="700" fill="#ffffff" text-anchor="middle">i</text>')
    return i.finish()


def icon_phone_link():
    i = Icon((92, 220, 140), (24, 160, 80))
    i.add(rrect(44, 24, 40, 80, 9, "#ffffff"))
    i.add(rrect(48, 32, 32, 60, 4, "#1d6b3c"))
    i.add(rrect(58, 96, 12, 3, 1.5, "#1d6b3c"))
    for k, a in enumerate((0.9, 0.6)):
        rr = 22 + k * 10
        i.add('<path d="M%s,52 a%s,%s 0 0 1 0,24" fill="none" stroke="#ffffff" stroke-opacity="%s" stroke-width="5" stroke-linecap="round"/>'
              % (f(88 + k * 8), rr / 2, rr / 2, a))
    return i.finish()


def icon_disk_utility():
    i = Icon((176, 180, 192), (110, 114, 126))
    i.add(rrect(28, 34, 72, 60, 10, i.lin((246, 246, 250), (206, 208, 216))))
    i.add('<circle cx="64" cy="60" r="18" fill="#3a3a44"/>')
    i.add('<path d="M64,60 L64,42 A18,18 0 0 1 81,66 Z" fill="#0a84ff"/>')
    i.add('<path d="M64,60 L81,66 A18,18 0 0 1 52,74 Z" fill="#30d158"/>')
    i.add('<circle cx="64" cy="60" r="5" fill="#e8e8ee"/>')
    i.add(rrect(36, 84, 18, 4, 2, "#ff9f0a"))
    i.add(rrect(60, 84, 32, 4, 2, "#9a9aa3"))
    return i.finish()


def icon_editor_clean():
    i = Icon((255, 255, 255), (226, 226, 232))
    i.add(rrect(26, 24, 76, 16, 6, i.lin((255, 214, 10), (255, 186, 0))))
    for k, wd in enumerate((64, 70, 52, 66, 40)):
        i.add(rrect(32, 52 + k * 10, wd, 3.2, 1.6, "#9a9aa3"))
    i.add('<path d="M78,98 L100,62 L108,67 L86,103 L76,107 Z" fill="#ff9f0a"/>')
    i.add('<path d="M76,107 L78,98 L86,103 Z" fill="#3a3a40"/>')
    return i.finish()


if __name__ == "__main__":
    plasma_theme()
    aurorae_theme()
    icons()
    print("Voxar art généré dans", ROOT)
