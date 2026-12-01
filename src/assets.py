"""Bilder, Logo als SVG, Favicons und OG-Bild fuer die Eco-Green-Website.

Quelle der Logos und der Fotos von 2022: recherche/roh/bilder (eco-green.ch, abgerufen 21.10.2026).
Fotos vom 12.11.2026: fotos-mahissa-2026-11-12 (von Mahissa Ganz-Yasri per WhatsApp, ohne Filter).
Aufruf: python assets.py               (alles, schreibt nach ../docs/img und ../docs)
        python assets.py --fotos-neu   (nur die Fotos vom 12.11.2026, der Rest bleibt unberuehrt)
OG-Bilder der Ratgeber-Artikel: og_artikel(), aufgerufen von bauen.py nur fuer fehlende oder geaenderte
Artikel (Stempel in og-ratgeber.json). Seit 12.11.2026 nie mehr ganz laufen lassen: das kodiert alle
bestehenden Bilder neu.
"""
from pathlib import Path
import io
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter

HIER = Path(__file__).resolve().parent
ROH = HIER.parents[1] / "recherche" / "roh" / "bilder"
OUT = HIER.parent / "docs"
IMG = OUT / "img"
IMG.mkdir(parents=True, exist_ok=True)

GRUEN = (41, 102, 47)      # #29662F, Logo gemessen
TINTE = (20, 20, 15)
KALK = (243, 247, 239)
OCKER = (240, 178, 62)

# Fotos: Schluessel -> (Datei, Ausschnitt als Anteil links, oben, rechts, unten)
FOTOS = {
    "kran":       ("b_5.05.jpg", (0, 0, 1, 1)),
    "garten":     ("b_4.05.jpg", (0, 0, 1, 1)),
    "bohrmeister":("b_6.05.jpg", (0, 0, 1, 1)),
    "verteiler":  ("b_3.05.jpg", (0, 0, 1, 1)),
    "feld":       ("w_WhatsApp-Image-2022-02-16-at-06.21.58-21.jpg", (0, 0, 1, 1)),
    "feld2":      ("w_WhatsApp-Image-2022-02-16-at-06.21.58.jpg", (0, 0, 1, 1)),
    "raupe":      ("w_WhatsApp-Image-2022-02-16-at-06.21.54-2.jpg", (0, 0, 1, 1)),
    "rot-logo":   ("w_WhatsApp-Image-2022-02-16-at-06.22.09.jpg", (0, 0, 1, 1)),
    "rot-grube":  ("w_WhatsApp-Image-2022-02-16-at-06.22.07-4.jpg", (0, 0, 1, 1)),
    "rot-nah":    ("w_WhatsApp-Image-2022-02-16-at-06.22.07-2.jpg", (0, 0, 1, 1)),
    "mast":       ("w_WhatsApp-Image-2022-02-16-at-06.22.08-1.jpg", (0, 0, 1, 1)),
    "herbst":     ("w_WhatsApp-Image-2022-02-16-at-06.21.59.jpg", (0, 0, 1, 1)),
    "dorf":       ("WhatsApp-Image-2022-02-16-at-06.21.52-480x765.jpg", (0, 0, 1, 1)),
}
# Fotos vom 12.11.2026. Ausschnitte so gewaehlt, dass keine Gesichter, Kennzeichen,
# fremden Firmenschilder oder Aufkleber anderer Bohrfirmen im Bild sind.
NEU = HIER.parents[1] / "fotos-mahissa-2026-11-12"
_W = "WhatsApp Image 2026-11-12 at "
FOTOS_NEU = {
    "efh":             (_W + "13.24.21.jpeg", (0, 0, 1, 1)),             # quer
    "maylin":          (_W + "13.24.19.jpeg", (0, 0, 1, 1)),             # hoch
    "aggregat":        (_W + "13.24.20 (1).jpeg", (0, 0, 1, 1)),         # hoch
    "team":            (_W + "13.24.20 (6).jpeg", (0, 0, 1, 1)),         # hoch, Galerie
    "team-quer":       (_W + "13.24.20 (6).jpeg", (0, 0.4375, 1, 1)),    # 4:3, Seitenkopf
    "team-nah":        (_W + "13.24.20 (8).jpeg", (0, 0.40, 1, 0.9625)), # 4:3, Bildreihe
    "hang":            (_W + "13.24.21 (1).jpeg", (0, 0, 1, 1)),         # hoch
    "aggregat-quer":   (_W + "13.24.20 (1).jpeg", (0, 0.4375, 1, 1)),    # 4:3, Seitenkopf Ablauf
    # 13.24.33.jpeg (Kompressor) seit 13.11.2026 nicht mehr verwendet: Aufkleber «gadola» am Geraet (Entscheid Sinan)
    "verteiler-14":    (_W + "13.21.49.jpeg", (0, 0, 1, 1)),             # quer
    "verteiler-grube": (_W + "13.24.20 (10).jpeg", (0, 0, 1, 1)),        # hoch
    "sondenkopf":      (_W + "13.24.20 (5).jpeg", (0, 0.36, 1, 0.9225)), # 4:3, Leistungen
    "nachher":         (_W + "13.24.20 (2).jpeg", (0, 0.39, 1, 1)),      # ohne Firmenschild und Autos
}
KOERNIG = {"verteiler-grube"}   # viel Erdreich im Bild, ohne Weichzeichner ueber 200 KB
BREITEN = (480, 800, 1200)
GROSS = {"kran", "garten"}


def grau(im: Image.Image) -> Image.Image:
    """Farbfotos, seit 21.10.2026 auf Sinans Wunsch nicht mehr schwarzweiss. Nur sanfter Kontrast."""
    return ImageOps.autocontrast(im, cutoff=(0.3, 0.3), preserve_tone=True)


def fotos(liste=None, quelle=None, weich=True):
    """weich: leichter Weichzeichner gegen die Artefakte der kleinen Bilder von 2022."""
    liste = FOTOS if liste is None else liste
    quelle = ROH if quelle is None else quelle
    masse = {}
    for key, (datei, (l, o, r, u)) in liste.items():
        im = ImageOps.exif_transpose(Image.open(quelle / datei)).convert("RGB")
        w, h = im.size
        im = im.crop((int(l * w), int(o * h), int(r * w), int(u * h)))
        im = grau(im)
        if weich or key in KOERNIG:
            im = im.filter(ImageFilter.GaussianBlur(0.6))
        w, h = im.size
        breiten = BREITEN if key in GROSS else BREITEN[:2]
        for b in breiten:
            if b > w and b != BREITEN[0]:
                continue
            bb = min(b, w)
            hh = round(h * bb / w)
            k = im.resize((bb, hh), Image.LANCZOS)
            q = {480: 70, 800: 60, 1200: 52}[b] if weich else {480: 62, 800: 52, 1200: 48}[b]
            k = k.convert("L") if False else k
            k.save(IMG / f"{key}-{b}.webp", "WEBP", quality=q, method=6)
        masse[key] = (w, h, [b for b in breiten if b <= w or b == breiten[0]])
    return masse


# ---------- Logo als Vektor ----------

def _pfade(maske: np.ndarray, eps: float, min_hoehe: int = 0, unten: int = 0) -> str:
    cnts, _ = cv2.findContours(maske, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    teile = []
    for c in cnts:
        if cv2.contourArea(c) < 6:
            continue
        x_, y_, w_, h_ = cv2.boundingRect(c)
        if min_hoehe and h_ < min_hoehe and y_ > unten:
            continue
        a = cv2.approxPolyDP(c, eps, True)[:, 0, :]
        if len(a) < 3:
            continue
        teile.append("M" + " ".join(f"{x},{y}" for x, y in a) + "Z")
    return "".join(teile)


def logo_svg():
    # Wortmarke: 821x308 Original, 4-fach hochgerechnet und geglaettet
    src = Image.open(ROH / "logo_Ecogreen_1.png").convert("RGBA")
    f = 4
    big = src.resize((src.width * f, src.height * f), Image.LANCZOS)
    a = np.array(big).astype(int)
    alpha = a[:, :, 3]
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    gruen = ((g - r) > 25) & (alpha > 110)
    grau_ = ((g - r) <= 25) & (alpha > 110)

    def glatt(m):
        m = (m * 255).astype(np.uint8)
        m = cv2.GaussianBlur(m, (5, 5), 0)
        return (m > 127).astype(np.uint8) * 255

    UNTEN = int(big.height * 0.70)
    pg = _pfade(glatt(gruen), 1.2, min_hoehe=int(big.height * 0.18), unten=UNTEN)
    # ohne die feinen Linien und die URL-Zeile unter «green»: nur Formen ab 18 Prozent der Logohoehe
    pa = _pfade(glatt(grau_), 1.2, min_hoehe=int(big.height * 0.18), unten=UNTEN)
    W, H = big.size
    # enger Rahmen
    keep = np.zeros(alpha.shape, np.uint8)
    for m_, mh in ((glatt(gruen), 0), (glatt(grau_), int(big.height * 0.18))):
        cs, _ = cv2.findContours(m_, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in cs:
            bx, by, bw, bh = cv2.boundingRect(c)
            if cv2.contourArea(c) >= 6 and (bh >= int(big.height * 0.18) or by <= UNTEN):
                cv2.drawContours(keep, [c], -1, 255, -1)
    ys, xs = np.where(keep > 0)
    x0, y0, x1, y1 = xs.min() - 4, ys.min() - 4, xs.max() + 4, ys.max() + 4
    vb = f"{x0} {y0} {x1 - x0} {y1 - y0}"
    def svg(c1, c2):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="Eco Green">'
                f'<path fill="{c1}" fill-rule="evenodd" d="{pg}"/>'
                f'<path fill="{c2}" fill-rule="evenodd" d="{pa}"/></svg>')
    (IMG / "logo.svg").write_text(svg("#29662F", "#3E3E3E"), encoding="utf-8")
    (IMG / "logo-hell.svg").write_text(svg("#F2EEE3", "#F2EEE3"), encoding="utf-8")
    return (int(x1 - x0), int(y1 - y0))


def bildmarke():
    """Weisses Blattpaar auf gruenem Quadrat, als Vektor fuer das Favicon."""
    src = Image.open(ROH / "logo-eco-green.png").convert("RGBA")
    s = src.resize((1024, 1024), Image.LANCZOS)
    a = np.array(s).astype(int)
    weiss = (a[:, :, 0] > 200) & (a[:, :, 1] > 200) & (a[:, :, 2] > 200) & (a[:, :, 3] > 128)
    m = cv2.GaussianBlur((weiss * 255).astype(np.uint8), (5, 5), 0)
    m = ((m > 127) * 255).astype(np.uint8)
    p = _pfade(m, 1.6)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">'
           '<style>@media (prefers-color-scheme:dark){.g{fill:#3C8C44}}</style>'
           '<rect class="g" width="1024" height="1024" fill="#26672F"/>'
           f'<path fill="#fff" fill-rule="evenodd" d="{p}"/></svg>')
    (OUT / "favicon.svg").write_text(svg, encoding="utf-8")
    # Raster aus dem Original (sauberer als aus dem Pfad)
    q = src.convert("RGB")
    for n, px in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
        q.resize((px, px), Image.LANCZOS).save(OUT / n if n.startswith("apple") else IMG / n, optimize=True)
    q.resize((48, 48), Image.LANCZOS).save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    # maskable: Blattpaar auf 62 Prozent verkleinert, voller gruener Grund
    m = Image.new("RGB", (512, 512), (38, 103, 47))
    k = q.resize((318, 318), Image.LANCZOS)
    m.paste(k, (97, 97))
    m.save(IMG / "icon-maskable-512.png", optimize=True)
    return q


def og_bild(name="og", z1="Wir bohren", z2="nach Wärme.", fotokey="b_5.05.jpg", oben=0.35):
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), KALK)
    d = ImageDraw.Draw(im)
    foto = grau(Image.open(ROH / fotokey).convert("RGB"))
    fw, fh = 470, 630
    foto = ImageOps.fit(foto, (fw, fh), Image.LANCZOS, centering=(0.5, oben))
    im.paste(foto, (W - fw, 0))
    ttf = HIER / "schibsted.ttf"
    def schrift(px, wght):
        f = ImageFont.truetype(str(ttf), px)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        return f
    mono = ImageFont.truetype(str(HIER / "plexmono500.ttf"), 24)
    # Logo-Raster
    logo = Image.open(ROH / "logo_Ecogreen_1.png").convert("RGBA")
    logo.thumbnail((250, 100), Image.LANCZOS)
    im.paste(logo, (64, 56), logo)
    d.text((64, 200), "ERDSONDENBOHRUNGEN · REGENSDORF ZH", font=mono, fill=GRUEN)
    px = 88
    while px > 50:
        t = schrift(px, 850)
        if max(d.textlength(z1, font=t), d.textlength(z2, font=t)) <= 640:
            break
        px -= 4
    d.text((60, 240), z1, font=t, fill=TINTE)
    d.text((60, 240 + int(px * 1.09)), z2, font=t, fill=GRUEN)
    # Siegel-Kasten mit hartem Schatten
    x, y, w, h = 64, 488, 520, 78
    d.rectangle([x, y, x + w, y + h], fill=GRUEN)
    d.text((x + 22, y + 24), "FWS-GÜTESIEGEL FÜR BOHRFIRMEN", font=mono, fill=(255, 255, 255))
    im.save(IMG / f"{name}.jpg", "JPEG", quality=86, optimize=True, progressive=True)


def foto_quelle(key):
    """Originalfoto zu einem Schluessel aus bilder.json, mit demselben Ausschnitt wie auf der Website."""
    if key in FOTOS_NEU:
        datei, (l, o, r, u) = FOTOS_NEU[key]
        im = ImageOps.exif_transpose(Image.open(NEU / datei)).convert("RGB")
    elif key in FOTOS:
        datei, (l, o, r, u) = FOTOS[key]
        im = ImageOps.exif_transpose(Image.open(ROH / datei)).convert("RGB")
    else:
        raise KeyError(f"kein Foto mit Schluessel {key}")
    w, h = im.size
    return grau(im.crop((int(l * w), int(o * h), int(r * w), int(u * h))))


def og_artikel(name, titel, fotokey, ziel=None):
    """OG-Bild 1200 x 630 fuer einen Ratgeber-Artikel, gesetzt wie og_bild(): Foto rechts, Logo, Monozeile,
    Titel umbrochen (letzte Zeile gruen), Siegelkasten. Wird von bauen.py nur fuer fehlende oder geaenderte
    Artikel aufgerufen, bestehende Bilder bleiben unberuehrt."""
    ziel = Path(ziel) if ziel else IMG
    ziel.mkdir(parents=True, exist_ok=True)
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), KALK)
    d = ImageDraw.Draw(im)
    fw, fh = 470, 630
    foto = ImageOps.fit(foto_quelle(fotokey), (fw, fh), Image.LANCZOS, centering=(0.5, 0.45))
    im.paste(foto, (W - fw, 0))
    ttf = HIER / "schibsted.ttf"
    def schrift(px, wght):
        f = ImageFont.truetype(str(ttf), px)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        return f
    mono = ImageFont.truetype(str(HIER / "plexmono500.ttf"), 24)
    logo = Image.open(ROH / "logo_Ecogreen_1.png").convert("RGBA")
    logo.thumbnail((250, 100), Image.LANCZOS)
    im.paste(logo, (64, 56), logo)
    d.text((64, 200), "RATGEBER · ERDWÄRMESONDEN", font=mono, fill=GRUEN)
    woerter = titel.split()
    for px in range(76, 38, -4):
        t = schrift(px, 850)
        zeilen, z = [], ""
        for wort in woerter:
            probe = (z + " " + wort).strip()
            if d.textlength(probe, font=t) <= 640 or not z:
                z = probe
            else:
                zeilen.append(z)
                z = wort
        zeilen.append(z)
        if len(zeilen) <= 4 and len(zeilen) * int(px * 1.09) <= 216 and all(d.textlength(x, font=t) <= 660 for x in zeilen):
            break
    for i, zeile in enumerate(zeilen):
        d.text((60, 240 + i * int(px * 1.09)), zeile, font=t, fill=GRUEN if i == len(zeilen) - 1 else TINTE)
    x, y, w, h = 64, 488, 520, 78
    d.rectangle([x, y, x + w, y + h], fill=GRUEN)
    d.text((x + 22, y + 24), "FWS-GÜTESIEGEL FÜR BOHRFIRMEN", font=mono, fill=(255, 255, 255))
    im.save(ziel / f"{name}.jpg", "JPEG", quality=86, optimize=True, progressive=True)


def og_karte(ziel_datei, zeilen, fotokey, label="ERDSONDENBOHRUNGEN · REGENSDORF ZH", oben=0.45, gruen_ab=None):
    """Teilen-Bild 1200 x 630 (seit 01.12.2026 fuer alle Seiten und Artikel gleich gesetzt).
    Links Logo, Monozeile, Titel (letzte Zeile oder ab gruen_ab gruen), unten Siegelkasten und Domain.
    Rechts ein Foto von Eco Green im selben Ausschnitt wie auf der Website (foto_quelle).
    zeilen: Liste fester Zeilen oder ein Text, der umbrochen wird. Alles Wichtige liegt im mittleren
    Bereich 1080 x 566, damit X, LinkedIn und WhatsApp nichts abschneiden."""
    W, H, FW = 1200, 630, 500
    im = Image.new("RGB", (W, H), KALK)
    d = ImageDraw.Draw(im)
    foto = ImageOps.fit(foto_quelle(fotokey), (FW, H), Image.LANCZOS, centering=(0.5, oben))
    im.paste(foto, (W - FW, 0))
    d.rectangle([W - FW, 0, W - FW + 7, H], fill=GRUEN)          # Kante zwischen Text und Bild
    ttf = HIER / "schibsted.ttf"
    def schrift(px, wght):
        f = ImageFont.truetype(str(ttf), px)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        return f
    mono = ImageFont.truetype(str(HIER / "plexmono500.ttf"), 22)
    logo = Image.open(ROH / "logo_Ecogreen_1.png").convert("RGBA")
    logo = logo.crop(logo.getbbox())
    logo.thumbnail((236, 100), Image.LANCZOS)
    im.paste(logo, (64, 52), logo)
    d.text((66, 186), label, font=mono, fill=GRUEN)
    breite = W - FW - 62 - 36
    feste = isinstance(zeilen, (list, tuple))
    # Woerter mit Bindestrich duerfen nach dem Bindestrich umbrechen (Erdwärmesonden-Bohrfirmen)
    teile = []
    for wort in ([] if feste else zeilen.split()):
        stuecke = wort.split("-")
        for j, st in enumerate(stuecke):
            teile.append((st + ("-" if j < len(stuecke) - 1 else ""), j == 0))
    for px in range(84, 40, -2):
        t = schrift(px, 820)
        if feste:
            z = list(zeilen)
        else:
            z, akt = [], ""
            for st, neu_wort in teile:
                probe = (akt + (" " if neu_wort and akt else "") + st)
                if d.textlength(probe, font=t) <= breite or not akt:
                    akt = probe
                else:
                    z.append(akt)
                    akt = st
            z.append(akt)
        zh = int(px * 1.08)
        if len(z) <= 3 and len(z) * zh <= 236 and all(d.textlength(x, font=t) <= breite for x in z):
            break
    y0 = 222 + max(0, 250 - len(z) * zh) // 2
    gruen = gruen_ab if gruen_ab is not None else len(z) - 1
    for i, zeile in enumerate(z):
        d.text((62, y0 + i * zh), zeile, font=t, fill=GRUEN if i >= gruen else TINTE)
    siegel = "FWS-GÜTESIEGEL FÜR BOHRFIRMEN"
    sw = int(d.textlength(siegel, font=mono))
    x, y, h = 64, 500, 64
    d.rectangle([x, y, x + sw + 40, y + h], fill=GRUEN)
    d.text((x + 20, y + 19), siegel, font=mono, fill=(255, 255, 255))
    d.text((x + sw + 64, y + 19), "eco-green.ch", font=mono, fill=TINTE)
    ziel_datei = Path(ziel_datei)
    ziel_datei.parent.mkdir(parents=True, exist_ok=True)
    im.save(ziel_datei, "JPEG", quality=84, optimize=True, progressive=True, subsampling="4:2:0")


def icons_neu(docs=None):
    """Favicon-Satz aus dem Original-Logo (4906 px), seit 01.12.2026: ICO mit 16, 32, 48 je einzeln
    verkleinert und leicht nachgeschaerft, PNG 96 fuer Google, apple-touch 180, 192, 512, maskable 512
    (Blatt im inneren Kreis mit 40 Prozent Radius), Logo 600 x 600 auf Weiss fuer das Schema."""
    docs = Path(docs) if docs else OUT
    img = docs / "img"
    src = Image.open(ROH / "logo-eco-green.png").convert("RGB")
    def klein(px, schaerfe=True):
        k = src.resize((px, px), Image.LANCZOS)
        return k.filter(ImageFilter.UnsharpMask(radius=0.5, percent=35, threshold=2)) if (schaerfe and px <= 16) else k
    ico = [klein(s) for s in (16, 32, 48)]
    ico[2].save(docs / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=ico[:2])
    klein(96).save(docs / "favicon-96x96.png", optimize=True)
    klein(180, False).save(docs / "apple-touch-icon.png", optimize=True)
    klein(192, False).save(img / "icon-192.png", optimize=True)
    klein(512, False).save(img / "icon-512.png", optimize=True)
    gruen = src.getpixel((8, 8))
    m = Image.new("RGB", (512, 512), gruen)
    k = src.resize((372, 372), Image.LANCZOS)   # Blatt reicht bis 0.485 der Kante, 372 px bleibt sicher im Kreis r = 205
    m.paste(k, (70, 70))
    m.save(img / "icon-maskable-512.png", optimize=True)
    logo = Image.open(ROH / "logo_Ecogreen_1.png").convert("RGBA")
    logo = logo.crop(logo.getbbox())
    logo.thumbnail((520, 520), Image.LANCZOS)
    q = Image.new("RGB", (600, 600), (255, 255, 255))
    q.paste(logo, ((600 - logo.width) // 2, (600 - logo.height) // 2), logo)
    q.save(img / "logo-600.png", optimize=True)


if __name__ == "__main__":
    import json, sys
    if "--fotos-neu" in sys.argv:
        daten = json.loads((HIER / "bilder.json").read_text(encoding="utf-8"))
        neu = fotos(FOTOS_NEU, NEU, weich=False)
        daten["fotos"].update({k: list(v) for k, v in neu.items()})
        (HIER / "bilder.json").write_text(json.dumps(daten, indent=1), encoding="utf-8")
        print(json.dumps(neu))
        sys.exit()
    m = fotos()
    m.update(fotos(FOTOS_NEU, NEU, weich=False))
    lw = logo_svg()
    bildmarke()
    og_bild("og", "Erdwärmesonden", "für Ihre Wärmepumpe.", "b_4.05.jpg", 0.4)
    for n, a, b, f, o in [
        ("og-leistungen", "Leistungen", "bis in den Heizraum.", "b_3.05.jpg", 0.5),
        ("og-ablauf", "In sechs Schritten", "zur Erdwärme.", "w_WhatsApp-Image-2022-02-16-at-06.21.58.jpg", 0.5),
        ("og-foerderung", "CHF 6'800", "vom Kanton Zürich.", "b_5.05.jpg", 0.35),
        ("og-referenzen", "Baustellen", "im Kanton Zürich.", "w_WhatsApp-Image-2022-02-16-at-06.21.58-21.jpg", 0.5),
        ("og-ueber-uns", "Von Regensdorf", "in Ihren Garten.", "w_WhatsApp-Image-2022-02-16-at-06.22.09.jpg", 0.5),  # neu gesetzt 12.11.2026, nur dieses Bild
        ("og-kontakt", "Offerte anfragen", "044 400 20 20", "b_6.05.jpg", 0.4),
    ]:
        og_bild(n, a, b, f, o)
    (HIER / "bilder.json").write_text(json.dumps({"fotos": m, "logo": lw}, indent=1), encoding="utf-8")
    print(json.dumps(m)); print("logo", lw)
