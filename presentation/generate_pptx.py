# -*- coding: utf-8 -*-
"""Génère la soutenance PowerPoint AeroSentinel AI.

    python presentation/generate_pptx.py

Sortie : presentation/AeroSentinel_AI_Soutenance.pptx
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "reports" / "figures"
OUT = Path(__file__).resolve().parent / "AeroSentinel_AI_Soutenance.pptx"

# ---------------------------------------------------------------------------
# Thème
# ---------------------------------------------------------------------------
BG = RGBColor(0x07, 0x16, 0x24)
BG2 = RGBColor(0x0C, 0x25, 0x3A)
CARD = RGBColor(0x10, 0x28, 0x3D)
CYAN = RGBColor(0x3F, 0xD0, 0xD4)
ORANGE = RGBColor(0xFF, 0x9D, 0x4D)
GREEN = RGBColor(0x37, 0xD3, 0x9B)
RED = RGBColor(0xFF, 0x5C, 0x6C)
WHITE = RGBColor(0xE8, 0xF2, 0xFB)
MUTED = RGBColor(0x9B, 0xB4, 0xC9)
DARKTXT = RGBColor(0x07, 0x16, 0x24)

FONT = "Segoe UI"
W, H = 13.333, 7.5

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)

SLIDE_NO = {"n": 0}


def new_slide():
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    SLIDE_NO["n"] += 1
    # barre d'accent en haut
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CYAN
    bar.line.fill.background()
    # numéro
    tb = s.shapes.add_textbox(Inches(W - 0.9), Inches(H - 0.42), Inches(0.7), Inches(0.3))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = f"{SLIDE_NO['n']:02d}"
    r.font.size = Pt(10)
    r.font.color.rgb = MUTED
    r.font.name = FONT
    return s


def tx(slide, left, top, width, height, text="", size=16, color=WHITE, bold=False,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False, spacing=4):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_after = Pt(spacing)
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.color.rgb = color
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = FONT
    return box


def header(slide, kicker, title, title_size=31):
    tx(slide, 0.75, 0.42, 11.8, 0.3, kicker.upper(), 10.5, CYAN, True)
    tx(slide, 0.75, 0.72, 11.9, 1.05, title, title_size, WHITE, True)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.75), Inches(1.72),
                                  Inches(1.1), Inches(0.045))
    line.fill.solid()
    line.fill.fore_color.rgb = ORANGE
    line.line.fill.background()


def bullets(slide, items, left=0.75, top=1.95, width=6.1, height=4.9, size=15.5, gap=9):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    first = True
    for item in items:
        if isinstance(item, tuple):
            text, kind = item
        else:
            text, kind = item, "normal"
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap)
        p.level = 0
        if kind == "sub":
            p.level = 1
        # marqueur
        marker = "▸  " if kind == "normal" else "–  "
        if kind in ("title",):
            marker = ""
        mr = p.add_run()
        mr.text = marker
        mr.font.size = Pt(size if kind != "sub" else size - 2)
        mr.font.color.rgb = CYAN if kind == "normal" else MUTED
        mr.font.bold = True
        mr.font.name = FONT
        # texte avec **gras** simple
        for i, part in enumerate(text.split("**")):
            if not part:
                continue
            r = p.add_run()
            r.text = part
            r.font.size = Pt(size if kind != "sub" else size - 2)
            r.font.color.rgb = WHITE if i % 2 else (WHITE if kind != "muted" else MUTED)
            r.font.bold = (i % 2 == 1) or kind == "title"
            r.font.name = FONT


def picture(slide, name, left, top, max_w, max_h):
    path = FIG / name
    if not path.exists():
        tx(slide, left, top, max_w, 0.4, f"[image absente : {name}]", 11, MUTED, italic=True)
        return
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))


def card(slide, left, top, width, height, fill=CARD, border=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top),
                                 Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if border:
        shp.line.color.rgb = border
        shp.line.width = Pt(1)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def kpi(slide, left, top, width, label, value, sub="", color=CYAN):
    card(slide, left, top, width, 1.35)
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top),
                                    Inches(width), Inches(0.055))
    accent.fill.solid()
    accent.fill.fore_color.rgb = color
    accent.line.fill.background()
    tx(slide, left + 0.18, top + 0.17, width - 0.3, 0.25, label.upper(), 9, MUTED, True)
    tx(slide, left + 0.18, top + 0.44, width - 0.3, 0.5, value, 24, WHITE, True)
    if sub:
        tx(slide, left + 0.18, top + 0.98, width - 0.3, 0.25, sub, 9, MUTED)


def table(slide, data, left, top, width, col_widths, row_h=0.36, font=11.5,
          header_fill=CYAN, header_color=DARKTXT, zoom_rows=None):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(left), Inches(top),
                                   Inches(width), Inches(row_h * rows))
    tbl = shape.table
    total = sum(col_widths)
    for i, cw in enumerate(col_widths):
        tbl.columns[i].width = Inches(width * cw / total)
    for ri, row in enumerate(data):
        tbl.rows[ri].height = Inches(row_h)
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if ri == 0 else CARD
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(font)
            r.font.name = FONT
            r.font.bold = ri == 0
            r.font.color.rgb = header_color if ri == 0 else WHITE
    return tbl


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def title_slide():
    s = new_slide()
    # bandeau droit avec capture
    pic_top = 0
    picture(s, "dashboard_executive_overview.jpeg", 7.25, 0.75, 5.45, 5.45)

    tx(s, 0.85, 0.85, 6.0, 0.35, "PROJET DATA & INTELLIGENCE ARTIFICIELLE", 11, CYAN, True)
    tx(s, 0.85, 1.35, 6.1, 1.0, "AeroSentinel AI", 54, WHITE, True)
    tx(s, 0.85, 2.5, 5.9, 0.45, "De la donnée de vol à la décision opérationnelle.",
       18, ORANGE, False, italic=True)
    tx(s, 0.85, 3.2, 5.75, 1.25,
       "À deux heures du départ : quel est le risque de retard à l’arrivée, pourquoi, et que faire ?",
       16, MUTED)
    for i, (label, color) in enumerate([("BTS On-Time 2024", CYAN), ("Open-Meteo", CYAN),
                                        ("5 hubs US", ORANGE), ("ML calibré · SHAP · 2 agents", GREEN)]):
        x = 0.85 + (i % 2) * 2.85
        y = 4.7 + (i // 2) * 0.55
        card(s, x, y, 2.65, 0.42, fill=BG2, border=CYAN)
        tx(s, x + 0.15, y + 0.08, 2.35, 0.26, label, 10.5, color, True)
    tx(s, 0.85, 6.35, 6.0, 0.3, "Prénom Nom · Formation · 2026", 12, MUTED)
    notes(s, "Bonjour. AeroSentinel AI transforme des données de vol réelles en décision : "
             "à T-2h, quel risque, pourquoi, que faire ?")


def agenda_slide():
    s = new_slide()
    header(s, "Sommaire", "Du problème à la décision : 6 étapes")
    items = [
        ("01", "Le problème", "Pourquoi anticiper ?", CYAN),
        ("02", "Les données", "BTS + Open-Meteo, 1,37 M vols", CYAN),
        ("03", "La prédiction", "Split temporel, modèle calibré", ORANGE),
        ("04", "L’explication", "Shapley + what-if", ORANGE),
        ("05", "Les agents", "Analyste + conseiller", GREEN),
        ("06", "Le produit", "Streamlit + BI", GREEN),
    ]
    for i, (num, title, sub, color) in enumerate(items):
        col, row = i % 3, i // 3
        x = 0.75 + col * 4.12
        y = 2.15 + row * 2.05
        card(s, x, y, 3.85, 1.65)
        tx(s, x + 0.22, y + 0.18, 0.6, 0.4, num, 20, color, True)
        tx(s, x + 0.85, y + 0.2, 2.8, 0.35, title, 16, WHITE, True)
        tx(s, x + 0.85, y + 0.75, 2.8, 0.6, sub, 11.5, MUTED)
    notes(s, "Je suis le chemin complet : problème, données, modèle, explication, agents, produit.")


def problem_slide():
    s = new_slide()
    header(s, "01 / Contexte", "Un retard coûte cher, et on ne sait pas assez tôt qui surveiller")
    bullets(s, [
        "**23,1 %** des vols 2024 sur 5 hubs US arrivent avec ≥ 15 min de retard.",
        "Retard moyen : **9,0 min** · 90ᵉ percentile : **49 min**.",
        "Conséquences : coûts, correspondances ratées, passagers, réactions en chaîne.",
        "Les outils classiques sont **descriptifs** : ils constatent après coup.",
        "Le besoin : **prioriser la surveillance à T−2 h**.",
    ], width=6.2, top=2.0)
    picture(s, "eda_airports.png", 7.0, 1.95, 5.7, 4.6)
    notes(s, "23 % de retards, 9 minutes en moyenne. Le besoin n'est pas de constater, mais d'anticiper.")


def idea_slide():
    s = new_slide()
    header(s, "02 / Idée", "Prédire, expliquer, décider — les trois piliers")
    cols = [
        ("PRÉDIRE", "Quel risque ?", "Probabilité calibrée de retard ≥ 15 min, à T−2 h.", CYAN),
        ("EXPLIQUER", "Pourquoi ?", "Contributions Shapley par vol + facteurs globaux.", ORANGE),
        ("DÉCIDER", "Que faire ?", "Niveau de risque, pistes de surveillance, what-if.", GREEN),
    ]
    for i, (title, q, body, color) in enumerate(cols):
        x = 0.75 + i * 4.12
        card(s, x, 2.05, 3.85, 3.35, border=color)
        tx(s, x + 0.25, 2.3, 3.3, 0.35, title, 18, color, True)
        tx(s, x + 0.25, 2.8, 3.3, 0.35, q, 14, WHITE, True)
        tx(s, x + 0.25, 3.35, 3.35, 1.5, body, 12.5, MUTED)
    card(s, 0.75, 5.75, 11.85, 0.8, fill=BG2, border=CYAN)
    tx(s, 1.0, 5.95, 11.3, 0.4,
       "Un produit complet, pas un notebook : ingestion → modèle → agents → dashboard.",
       14, WHITE, True)
    notes(s, "Trois piliers : prédire, expliquer, décider. Le périmètre : 2024, 5 hubs, BTS + Open-Meteo.")


def data_slide():
    s = new_slide()
    header(s, "03 / Données", "Trois sources, un an, cinq hubs")
    data = [
        ["Source", "Rôle", "Volume"],
        ["BTS On-Time", "Vols, horaires, retards, causes", "12 CSV · 7 079 061 lignes · 110 → 26 col."],
        ["Open-Meteo Archive (ERA5)", "Météo observée — EDA", "8 784 h × 5 aéroports"],
        ["Open-Meteo Hist. Forecast", "Météo prévue — modèle", "8 784 h × 5 aéroports"],
    ]
    table(s, data, 0.75, 2.0, 11.85, [3.0, 4.2, 4.6], row_h=0.55, font=12)
    bullets(s, [
        "**5 hubs** : Atlanta, Chicago O’Hare, Dallas/Fort Worth, Denver, New York JFK.",
        "**Pourquoi deux météos ?** L’archive sert à comprendre ; la prévision sert à prédire sans tricher.",
    ], top=4.55, width=11.5, size=14)
    notes(s, "BTS 7 millions de lignes, 12 mois. Deux météos : observée pour l'EDA, prévue pour le modèle.")


def arch_slide():
    s = new_slide()
    header(s, "04 / Méthode", "Un pipeline reproductible, de l’ingestion au dashboard")
    steps = [
        ("1", "Qualité", "contrôles, rapports"),
        ("2", "Intégration", "UTC, jointures, Parquet + DuckDB"),
        ("3", "EDA", "comprendre, figures"),
        ("4", "Features", "46 variables à T−2 h"),
        ("5", "Modèle", "5 candidats, split temporel, calibration"),
        ("6", "Explications", "Shapley local + global"),
        ("7", "Agents", "Analyst + Advisor"),
        ("8", "What-if", "simulations de scénarios"),
        ("9", "Streamlit", "4 espaces de décision"),
    ]
    for i, (num, title, sub) in enumerate(steps):
        col, row = i % 3, i // 3
        x = 0.75 + col * 4.12
        y = 2.0 + row * 1.45
        card(s, x, y, 3.85, 1.2)
        tx(s, x + 0.2, y + 0.16, 0.45, 0.35, num, 18, CYAN, True)
        tx(s, x + 0.7, y + 0.17, 3.0, 0.32, title, 14, WHITE, True)
        tx(s, x + 0.7, y + 0.58, 3.0, 0.45, sub, 10.5, MUTED)
    tx(s, 0.75, 6.45, 11.8, 0.35,
       "Chaque étape est relançable :  python scripts/run_pipeline.py --from features",
       11, CYAN, italic=True)
    notes(s, "9 étapes, chacune produit un artefact. Le pipeline est relançable à partir de n'importe quelle étape.")


def quality_slide():
    s = new_slide()
    header(s, "05 / Qualité & intégration", "22 fichiers contrôlés, zéro problème bloquant")
    bullets(s, [
        "**12/12 mois** BTS · **0 doublon** sur la clé vol.",
        "**0 trou horaire**, **0 doublon**, **0 valeur hors bornes** en météo.",
        "**0 échec** de conversion UTC · couverture météo **99,95 %**.",
        "327 retards > 1 000 min **conservés** : cas réels, pas des erreurs.",
        "Heures locales → UTC avec **gestion de l’heure d’été**.",
        "Jointure **exacte** vol ↔ météo prévue.",
        "Rotation de l’avion reconstruite (`tail_number`, 16 h).",
        "**1 367 537** vols · **1 363 255** legs entrants · **1 345 132** modelables.",
    ], width=11.6, top=2.0, size=14.5, gap=8)
    notes(s, "Audit : 12 mois, zéro doublon, zéro trou. Intégration : UTC, jointure exacte, rotation de l'avion.")


def eda1_slide():
    s = new_slide()
    header(s, "06 / Comprendre", "Où et quand les retards apparaissent-ils ?")
    bullets(s, [
        "**DFW 27,1 %** · ORD 23,7 % · DEN 22,8 % · JFK 21,1 % · **ATL 19,9 %**.",
        "Compagnies : **Frontier 30,2 %**, **American 30,0 %** … **Republic 14,1 %**.",
        "Les retards sont **structurés**, donc partiellement prévisibles.",
    ], width=5.9, top=2.0, size=14)
    picture(s, "eda_carriers.png", 6.75, 1.9, 5.95, 4.9)
    notes(s, "Les retards dépendent de l'aéroport, de la compagnie, de l'heure, du jour, de la saison.")


def eda_time_slide():
    s = new_slide()
    header(s, "07 / Comprendre", "Le temps raconte déjà une partie de l’histoire")
    bullets(s, [
        "**20 h** = créneau le plus à risque (**32,6 %**).",
        "**Vendredi** 25,5 % · **juillet** 33,5 %.",
        "La heatmap jour × heure montre des **blocs** : le risque n’est pas uniforme.",
        "Conséquence : l’heure, le jour et le mois sont des **features légitimes**.",
    ], width=11.6, top=1.95, height=1.45, size=14, gap=4)
    picture(s, "eda_time.png", 0.6, 3.55, 6.1, 3.25)
    picture(s, "eda_heatmap.png", 6.85, 3.55, 6.0, 3.25)
    notes(s, "Le risque se concentre le soir, le vendredi et en juillet. "
             "Ces motifs sont visibles dans la heatmap et justifient les features temporelles.")


def eda2_slide():
    s = new_slide()
    header(s, "08 / Comprendre", "La météo compte, mais moins que l’exploitation")
    bullets(s, [
        "Précipitations : **21,1 %** à 0 mm → **48,2 %** au-delà de 3 mm.",
        "Rafales : **19,8 %** sous 20 km/h → **33,4 %** au-delà de 50 km/h.",
        "Corrélation max : **pluie prévue 3 h** (ρ = 0,140), puis précipitations (0,131), pression (−0,112).",
        "**Association descriptive**, pas causalité.",
    ], width=5.9, top=2.0, size=14)
    picture(s, "eda_weather.png", 6.75, 1.9, 5.95, 4.9)
    notes(s, "La pluie fait passer de 21 à 48 % de retards. Mais les corrélations restent modestes.")


def eda3_slide():
    s = new_slide()
    header(s, "09 / Comprendre", "75 % des minutes de retard viennent de l’exploitation")
    data = [
        ["Cause déclarée", "Part"],
        ["Avion entrant en retard (late_aircraft)", "39,8 %"],
        ["Compagnie (carrier)", "35,7 %"],
        ["Réseau / contrôle aérien (NAS)", "18,1 %"],
        ["Météo (weather)", "6,3 %"],
        ["Sûreté (security)", "0,1 %"],
    ]
    table(s, data, 0.75, 2.0, 7.4, [5.6, 1.8], row_h=0.5, font=12.5)
    card(s, 8.45, 2.0, 4.15, 3.45, fill=BG2, border=ORANGE)
    tx(s, 8.7, 2.25, 3.7, 0.35, "⚠️ À dire absolument", 15, ORANGE, True)
    tx(s, 8.7, 2.8, 3.65, 2.4,
       "Ces causes sont déclarées APRÈS le vol.\n\n"
       "Elles ne sont JAMAIS utilisées comme variables prédictives.\n\n"
       "Elles éclairent le résultat, elles ne le produisent pas.",
       12.5, WHITE)
    tx(s, 0.75, 5.9, 11.8, 0.5,
       "Cohérence avec le modèle : le facteur n°1 est la marge après le vol entrant.",
       13, CYAN, True)
    notes(s, "Late aircraft 39,8 %, carrier 35,7 %, météo 6,3 %. Causes post-vol : EDA seulement.")


def features_slide():
    s = new_slide()
    header(s, "10 / Features", "46 variables, toutes disponibles à T−2 h")
    data = [
        ["Famille", "Exemples", "Nb"],
        ["Horaire & calendrier", "heure, jour, mois, pointe, jours fériés", "6"],
        ["Vol", "distance, durée programmée", "2"],
        ["Météo prévue", "température, pluie 3 h, rafales, visibilité, orage…", "20"],
        ["Historique de retards", "route / compagnie / aéroport, jours antérieurs", "5"],
        ["État de l’aéroport", "départs déjà effectués dans les 3 h avant T", "3"],
        ["Rotation de l’avion", "retard du vol précédent, escale, marge", "6"],
        ["Catégorielles", "compagnie, origine, destination, statut vol préc.", "4"],
    ]
    table(s, data, 0.75, 1.98, 11.85, [3.0, 7.2, 0.9], row_h=0.44, font=11.5)
    tx(s, 0.75, 5.55, 11.8, 0.4,
       "42 numériques + 4 catégorielles = 46 features.  Taux historiques lissés, jours strictement antérieurs.",
       13, CYAN, True)
    tx(s, 0.75, 6.1, 11.8, 0.5,
       "Chaque variable est choisie parce qu’elle est connue à T−2 h — pas parce qu’elle est disponible dans le fichier.",
       12.5, MUTED, italic=True)
    notes(s, "46 features en 6 familles. Historique calculé sur les jours précédents, jamais le jour même.")


def leakage_slide():
    s = new_slide()
    header(s, "11 / Rigueur", "Interdire au modèle de regarder le futur")
    bullets(s, [
        "Colonnes **post-vol interdites** : `arr_delay`, `arr_del15`, `taxi_out`, causes `post_*`, `actual_*`…",
        "Préfixes bannis : `arr_`, `post_`, `actual_`, `obs_`, `taxi_`.",
        "**`assert_no_leakage()`** vérifie chaque liste avant entraînement.",
        "**Tests automatisés** : modifier le futur ne change pas les features passées.",
        "Résultat : un modèle **déployable**, pas un modèle qui triche.",
    ], width=6.3, top=2.0, size=14.5)
    card(s, 7.35, 1.95, 5.2, 4.55, fill=RGBColor(0x05, 0x10, 0x1C), border=RED)
    tx(s, 7.6, 2.15, 4.7, 0.3, "config.py — extrait", 11, RED, True)
    code = (
        "POST_FLIGHT_COLUMNS = [\n"
        "  'arr_time', 'arr_delay',\n"
        "  'arr_del15', 'taxi_out',\n"
        "  'cancelled', 'diverted',\n"
        "  'post_carrier_delay',\n"
        "  'post_weather_delay',\n"
        "  'post_nas_delay', ...\n"
        "]\n\n"
        "assert_no_leakage(features)\n"
        "# → ValueError si fuite"
    )
    tx(s, 7.6, 2.6, 4.7, 3.6, code, 11, RGBColor(0xC9, 0xE8, 0xF5))
    notes(s, "Le garde-fou anti-fuite : colonnes interdites, fonction de vérification, tests qui modifient le futur.")


def protocol_slide():
    s = new_slide()
    header(s, "12 / Modélisation", "Un protocole honnête : split temporel + sélection sur validation")
    # timeline
    y = 2.25
    segs = [
        ("Entraînement", "1 janv. → 31 août", "887 774 vols", CYAN, 0.75, 4.55),
        ("Validation", "1 sept. → 31 oct.", "234 976 vols", ORANGE, 5.45, 3.15),
        ("Test", "1 nov. → 31 déc.", "222 382 vols", RED, 8.75, 3.85),
    ]
    for label, period, n, color, x, w in segs:
        card(s, x, y, w, 1.45, border=color)
        tx(s, x + 0.18, y + 0.15, w - 0.3, 0.28, label.upper(), 10.5, color, True)
        tx(s, x + 0.18, y + 0.48, w - 0.3, 0.3, period, 13, WHITE, True)
        tx(s, x + 0.18, y + 0.9, w - 0.3, 0.3, n, 12, MUTED)
    bullets(s, [
        "**Cible** : retard à l’arrivée ≥ 15 min · **horizon** T−2 h.",
        "**5 modèles** : logreg, Random Forest, HistGB, XGBoost, LightGBM.",
        "**Choix sur la validation** (PR-AUC), **jamais sur le test**.",
        "**Calibration isotonique** ajustée sur la validation.",
        "Le test ne sert qu’une fois, à la fin.",
    ], top=4.15, width=11.6, size=14)
    notes(s, "Split temporel : train janvier-août, validation septembre-octobre, test novembre-décembre.")


def results_slide():
    s = new_slide()
    header(s, "13 / Résultats", "LightGBM retenu : ROC-AUC 0,794 · PR-AUC 0,589")
    data = [
        ["Modèle", "PR-AUC val.", "ROC-AUC test", "PR-AUC test*"],
        ["LightGBM", "0,488", "0,794", "0,596"],
        ["XGBoost", "0,486", "0,793", "0,579"],
        ["HistGB", "0,484", "0,793", "0,592"],
        ["Random Forest", "0,466", "0,785", "0,573"],
        ["LogReg", "0,358", "0,745", "0,478"],
    ]
    table(s, data, 0.75, 1.98, 6.5, [2.2, 1.4, 1.45, 1.35], row_h=0.42, font=11.5)
    # KPI à droite
    kpi(s, 7.55, 1.98, 2.45, "ROC-AUC test", "0,794", "classement", CYAN)
    kpi(s, 10.15, 1.98, 2.45, "PR-AUC test", "0,589", "vs 0,195 naïf", ORANGE)
    kpi(s, 7.55, 3.55, 2.45, "Précision", "0,493", "seuil 0,239", GREEN)
    kpi(s, 10.15, 3.55, 2.45, "Rappel", "0,590", "des retards", GREEN)
    tx(s, 0.75, 5.55, 11.85, 0.3,
       "* PR-AUC test du modèle brut. Après calibration, le modèle retenu atteint 0,589.",
       9.5, MUTED, italic=True)
    card(s, 0.75, 5.95, 11.85, 0.85, fill=BG2, border=CYAN)
    tx(s, 1.0, 6.1, 11.3, 0.55,
       "ECE = 0,010 : quand le modèle annonce 40 %, cela se produit environ 40 % du temps.",
       14, WHITE, True)
    notes(s, "LightGBM gagne sur la validation. Sur le test : 0,794 ROC-AUC, 0,589 PR-AUC, ECE 0,010.")


def calibration_slide():
    s = new_slide()
    header(s, "14 / Confiance", "Des probabilités fiables, et stables par aéroport")
    bullets(s, [
        "**ECE = 0,010** : écart moyen probabilité ↔ fréquence observée.",
        "ROC-AUC par aéroport : **0,774 → 0,821** ; PR-AUC : **0,530 → 0,641**.",
        "Meilleur sur **DEN / DFW** (retards plus marqués) que sur ATL / ORD.",
        "Taux de base : **26,1 %** (train) → **19,5 %** (test) : dérive assumée.",
        "Seuils : Faible **< 19,6 %** · Modéré **< 52,2 %** · Élevé **≥ 52,2 %**.",
    ], width=5.7, top=2.0, size=13.5)
    picture(s, "model_evaluation.png", 6.55, 1.9, 6.15, 4.9)
    notes(s, "La calibration est excellente. Les performances varient selon l'aéroport, c'est normal.")


def explain_slide():
    s = new_slide()
    header(s, "15 / Explicabilité", "Pourquoi ce vol ? Les valeurs de Shapley, vol par vol")
    bullets(s, [
        "**Shapley par permutations**, modèle-agnostique.",
        "Propriété d’efficience : p(vol) − p(référence) = Σ contributions.",
        "Top facteurs : **marge après vol entrant**, heure, départs en retard à l’origine, compagnie, escale.",
        "Local : **rouge** = augmente, **vert** = diminue.",
        "⚠️ **Associations apprises, pas des causes.**",
    ], width=5.8, top=2.0, size=13.5)
    picture(s, "explain_global.png", 6.55, 1.9, 6.15, 4.9)
    notes(s, "Shapley additif. Top facteur : la marge après le vol entrant. Associations, pas causalité.")


def whatif_slide():
    s = new_slide()
    header(s, "16 / Décision", "« Et si les rafales atteignaient 70 km/h ? »")
    bullets(s, [
        "Scénarios : **rafales, vent, pluie, neige, visibilité, heure**.",
        "Le modèle recalcule la probabilité ; les autres variables restent figées.",
        "Exemple : **34 % → 58 %** avec rafales 70 km/h et 4 mm de pluie.",
        "⚠️ **Simulation du modèle** : ni prévision météo, ni causalité.",
        "Usage : tester la **sensibilité** avant de décider d’une action.",
    ], width=5.8, top=2.0, size=13.5)
    picture(s, "demo_explanation.png", 6.55, 1.9, 6.15, 4.9)
    notes(s, "Le what-if teste la sensibilité. C'est une simulation du modèle, pas une prévision.")


def agents_slide():
    s = new_slide()
    header(s, "17 / Agents", "Deux agents spécialisés, un orchestrateur, zéro invention")
    bullets(s, [
        "**Orchestrateur** : route la question vers le bon agent.",
        "**Agent 1 · Flight & Weather Analyst** : statistiques descriptives, SQL lecture seule.",
        "**Agent 2 · ML Risk & Decision Advisor** : risque, SHAP, actions, what-if.",
        "**Mode règles par défaut** (déterministe) ; LLM optionnel + repli automatique.",
        "**Chaque chiffre vient d’un outil** : appels affichés dans l’interface.",
        "SQL : un seul `SELECT`/`WITH`, pas d’accès fichier/réseau.",
    ], width=5.8, top=2.0, size=13)
    picture(s, "dashboard_ai_decision_center.jpeg", 6.55, 1.9, 6.15, 4.9)
    notes(s, "Deux agents, un orchestrateur. Pas d'invention : chaque chiffre vient d'un outil tracé.")


def agents_tools_slide():
    s = new_slide()
    header(s, "18 / Agents", "Ce que chaque agent sait faire")
    card(s, 0.75, 1.95, 5.75, 4.75, border=CYAN)
    tx(s, 1.0, 2.12, 5.2, 0.35, "🛰️ Agent 1 · Flight & Weather Analyst", 14, CYAN, True)
    tx(s, 1.0, 2.58, 5.2, 3.9,
       "• Classement aéroports / compagnies\n"
       "• Comparaison (JFK vs ATL)\n"
       "• Retards par heure / mois\n"
       "• Effet pluie et rafales\n"
       "• Situations extrêmes\n"
       "• Facteurs associés\n"
       "• SQL lecture seule (DuckDB)\n\n"
       "→ 10 outils · données réelles",
       12.5, WHITE)
    card(s, 6.8, 1.95, 5.8, 4.75, border=ORANGE)
    tx(s, 7.05, 2.12, 5.3, 0.35, "🧠 Agent 2 · ML Risk & Decision Advisor", 14, ORANGE, True)
    tx(s, 7.05, 2.58, 5.3, 3.9,
       "• Retrouver un vol (find_flights)\n"
       "• Probabilité calibrée (predict_risk)\n"
       "• Facteurs SHAP (explain_prediction)\n"
       "• Simulation (what_if)\n"
       "• Pistes de surveillance (recommend_actions)\n"
       "• Model card (performances, limites)\n\n"
       "→ 6 outils · modèle + données",
       12.5, WHITE)
    notes(s, "Agent 1 : 10 outils descriptifs. Agent 2 : 6 outils prédictifs. Le briefing enchaîne les deux.")


def streamlit1_slide():
    s = new_slide()
    header(s, "19 / Produit", "Un poste de contrôle, pas un notebook")
    bullets(s, [
        "**4 espaces** : Executive Overview · Flight & Weather Analytics · Predictive Intelligence · AI Decision Center.",
        "Thème sombre « tour de contrôle », cartes KPI, Plotly.",
        "Filtres : aéroports, compagnies, période.",
        "**Executive** : 5 KPI, mois, aéroports, heatmap jour × heure.",
        "**Analytics** : compagnies, temps, météo, extrêmes.",
    ], width=5.75, top=2.0, size=13)
    picture(s, "dashboard_flight_weather_analytics.jpeg", 6.55, 1.9, 6.15, 4.9)
    notes(s, "4 espaces. Executive : KPI et tendances. Analytics : diagnostic par compagnie, heure, météo.")


def streamlit2_slide():
    s = new_slide()
    header(s, "20 / Produit", "Du vol précis à la décision assistée")
    bullets(s, [
        "**Predictive** : jauge, écart au référentiel, facteurs SHAP, évaluation du modèle.",
        "**AI Center** : profils des agents, briefing en 2 panneaux, chat, what-if.",
        "**Outils tracés** sous chaque réponse.",
        "**Rejeu historique** : résultat réel affiché uniquement pour le backtest.",
        "Démo : 3 minutes, de la jauge au what-if.",
    ], width=5.75, top=2.0, size=13)
    picture(s, "dashboard_predictive_intelligence.jpeg", 6.55, 1.9, 6.15, 4.9)
    notes(s, "Predictive : jauge + SHAP. AI Center : briefing, chat, what-if. Tout est interactif et sourcé.")


def zoho_slide():
    s = new_slide()
    header(s, "21 / Industrialisation", "Un projet reproductible, testé et partageable")
    data = [
        ["Table Zoho", "Contenu", "Lignes"],
        ["AS_Airport_Day", "jour × aéroport", "1 830"],
        ["AS_Carrier_Day", "jour × compagnie × aéroport", "18 905"],
        ["AS_Weather_Impact", "retards par classe météo", "80"],
        ["AS_Model_Summary", "métriques du modèle", "4"],
        ["AS_Model_Calibration", "prédit vs observé", "50"],
        ["AS_Risk_Shortlist", "top 10 vols / jour / aéroport", "3 050"],
    ]
    table(s, data, 0.75, 1.98, 7.6, [2.6, 4.0, 1.0], row_h=0.42, font=11)
    bullets(s, [
        "**44 tests** automatisés.",
        "Pipeline **relançable** (`--from`, `--only`, `--synthetic`).",
        "**6 tables agrégées**, jamais le brut.",
        "Manifeste : hash, lignes, date.",
        "**Plan B** : `app/demo.py` + captures.",
    ], left=8.7, top=1.98, width=3.9, size=11.5, gap=7)
    tx(s, 0.75, 5.65, 11.8, 0.5,
       "Traçabilité : reports/ (qualité, EDA, modèle), model_metrics.json, modèle joblib.",
       12.5, MUTED, italic=True)
    notes(s, "44 tests, pipeline relançable, 6 tables BI agrégées avec manifeste. Jamais le brut.")


def limits_slide():
    s = new_slide()
    header(s, "22 / Rigueur", "Ce que le projet ne prétend pas faire")
    items = [
        ("1", "Prévisions historiques recomposées", "Pas exactement la prévision émise à T."),
        ("2", "Grille météo 9–25 km", "Pas un METAR de piste."),
        ("3", "Périmètre 2024 / 5 aéroports", "Pas de généralisation."),
        ("4", "Shapley & what-if", "Décrivent le modèle, pas la causalité."),
        ("5", "Dérive", "26,1 % → 19,5 % entre train et test."),
        ("6", "Causes BTS", "Déclaratives, post-vol, EDA uniquement."),
        ("7", "Prototype batch", "Pas de temps réel ni de décision auto."),
    ]
    for i, (num, title, sub) in enumerate(items):
        col, row = i % 2, i // 2
        x = 0.75 + col * 6.0
        y = 1.95 + row * 1.15
        if i == 6:
            x = 0.75
            y = 1.95 + 3 * 1.15
        card(s, x, y, 5.8, 0.98, fill=BG2, border=RED if i in (3, 5) else None)
        tx(s, x + 0.2, y + 0.13, 0.4, 0.3, num, 14, RED, True)
        tx(s, x + 0.62, y + 0.12, 5.0, 0.3, title, 12.5, WHITE, True)
        tx(s, x + 0.62, y + 0.48, 5.0, 0.35, sub, 10.5, MUTED)
    notes(s, "Les limites : prévisions recomposées, grille large, périmètre, non-causalité, dérive, causes post-vol, batch.")


def conclusion_slide():
    s = new_slide()
    header(s, "23 / Conclusion", "Une chaîne complète, de la donnée brute à la décision explicable")
    kpi(s, 0.75, 1.98, 3.75, "ROC-AUC test", "0,794", "classement", CYAN)
    kpi(s, 4.8, 1.98, 3.75, "PR-AUC test", "0,589", "vs 0,195 naïf", ORANGE)
    kpi(s, 8.85, 1.98, 3.75, "ECE", "0,010", "probabilités fiables", GREEN)
    bullets(s, [
        "**Livré** : pipeline, modèle calibré, explications, agents, dashboard, BI, 44 tests.",
        "**Valeur** : prioriser la surveillance à T−2 h, avec des raisons et des actions.",
    ], top=3.65, width=11.7, size=14)
    card(s, 0.75, 4.75, 11.85, 1.75, fill=BG2, border=CYAN)
    tx(s, 1.0, 4.92, 11.3, 0.35, "Perspectives", 14, CYAN, True)
    tx(s, 1.0, 5.32, 11.3, 1.05,
       "Météo temps réel (METAR/TAF)  ·  extension du périmètre  ·  coûts asymétriques  ·  "
       "monitoring de dérive  ·  API et alerting opérationnel.",
       12.5, WHITE)
    notes(s, "Livré : chaîne complète. Valeur : surveiller les bons vols. Perspectives : temps réel, périmètre, coûts, API.")


def thanks_slide():
    s = new_slide()
    tx(s, 0.9, 1.7, 11.5, 0.8, "Merci de votre attention", 44, WHITE, True)
    tx(s, 0.9, 2.65, 11.5, 0.45,
       "AeroSentinel AI — From flight data to intelligent decisions.",
       18, CYAN, italic=True)
    tx(s, 0.9, 3.45, 11.5, 1.2,
       "Démo :  streamlit run app/streamlit_app.py\n"
       "Plan B :  python app/demo.py\n"
       "Tests :  pytest -q tests",
       14, MUTED)
    card(s, 0.9, 5.35, 11.5, 0.9, fill=BG2, border=ORANGE)
    tx(s, 1.15, 5.55, 11.0, 0.5,
       "« Deux heures avant le départ : quel risque, pourquoi, et que faire ? »",
       15, ORANGE, True)
    notes(s, "Merci. Disponible pour les questions et une démo en direct.")


def build():
    title_slide()
    agenda_slide()
    problem_slide()
    idea_slide()
    data_slide()
    arch_slide()
    quality_slide()
    eda1_slide()
    eda_time_slide()
    eda2_slide()
    eda3_slide()
    features_slide()
    leakage_slide()
    protocol_slide()
    results_slide()
    calibration_slide()
    explain_slide()
    whatif_slide()
    agents_slide()
    agents_tools_slide()
    streamlit1_slide()
    streamlit2_slide()
    zoho_slide()
    limits_slide()
    conclusion_slide()
    thanks_slide()
    prs.save(OUT)
    print(f"OK — {len(prs.slides)} slides : {OUT}")


if __name__ == "__main__":
    build()
