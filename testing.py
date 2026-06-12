"""
Product Information Sheet Generator
Generates a PDF matching the BarBurrito-style layout.
Call generate_product_pdf(product_data) to produce a PDF bytes object
or save to a file — ready to wire up to any database/button handler.
"""

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle, Spacer
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus.flowables import HRFlowable
import io

# ── Brand colours ────────────────────────────────────────────────────────────
ORANGE      = colors.HexColor("#D2691E")
DARK_ORANGE = colors.HexColor("#B8540A")
GREEN       = colors.HexColor("#4A7C3F")
LIGHT_GREEN = colors.HexColor("#E8F5E0")
GREY_BG     = colors.HexColor("#F5F5F5")
DARK_GREY   = colors.HexColor("#333333")
MID_GREY    = colors.HexColor("#666666")
TABLE_HEADER= colors.HexColor("#5B8C3E")
TABLE_ALT   = colors.HexColor("#F0F7EC")
BORDER      = colors.HexColor("#CCCCCC")

# ── Page layout ───────────────────────────────────────────────────────────────
PAGE_W, PAGE_H = landscape(letter)  # 792 x 612 pts
MARGIN         = 0.5 * inch
SIDEBAR_W      = 0.55 * inch
COL_GAP        = 0.18 * inch
CONTENT_W      = PAGE_W - MARGIN * 2 - SIDEBAR_W
COL_W          = (CONTENT_W - COL_GAP * 2) / 3   # three equal columns


# ─────────────────────────────────────────────────────────────────────────────
#  Main entry point
# ─────────────────────────────────────────────────────────────────────────────

def generate_product_pdf(product_data: dict, output_path: str | None = None) -> bytes:
    """
    Generate a Product Information Sheet PDF.

    Parameters
    ----------
    product_data : dict  — see SAMPLE_PRODUCT at the bottom for keys
    output_path  : str | None  — if given, also saves to disk

    Returns
    -------
    bytes  — raw PDF bytes (pipe to HTTP response, save to DB, etc.)
    """
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=landscape(letter))
    _draw_page(c, product_data)
    c.save()
    pdf_bytes = buf.getvalue()

    if output_path:
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"Saved -> {output_path}")

    return pdf_bytes


# ─────────────────────────────────────────────────────────────────────────────
#  Page renderer
# ─────────────────────────────────────────────────────────────────────────────

def _draw_page(c: canvas.Canvas, p: dict):
    w, h = PAGE_W, PAGE_H

    # ── Orange left sidebar ────────────────────────────────────────────────
    c.setFillColor(ORANGE)
    c.rect(0, 0, SIDEBAR_W, h, fill=1, stroke=0)

    # Rotated sidebar label
    c.saveState()
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.translate(SIDEBAR_W / 2, h / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "PRODUCT INFORMATION SHEET")
    c.restoreState()

    # ── Light background ───────────────────────────────────────────────────
    c.setFillColor(colors.white)
    c.rect(SIDEBAR_W, 0, w - SIDEBAR_W, h, fill=1, stroke=0)

    # Content starts here
    x0    = SIDEBAR_W + MARGIN          # left edge of content
    y_top = h - MARGIN                  # top y

    # Split into three columns
    col1_x = x0
    col2_x = x0 + COL_W + COL_GAP
    col3_x = x0 + (COL_W + COL_GAP) * 2

    y = y_top

    # ── A. Product Name ────────────────────────────────────────────────────
    y = _section_label(c, col1_x, y, "A.")
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(DARK_GREY)
    c.drawString(col1_x + 18, y, "Product Name:")
    y -= 14
    c.setFillColor(ORANGE)
    c.setFont("Helvetica-Bold", 10)
    name_lines = _wrap_text(p.get("product_name", ""), col1_x + 16, COL_W - 16, c, "Helvetica-Bold", 10)
    for line in name_lines:
        c.drawString(col1_x + 16, y, line)
        y -= 13
    y -= 4

    # ── Product image placeholder ──────────────────────────────────────────
    img_h = 1.2 * inch
    c.setFillColor(GREY_BG)
    c.setStrokeColor(BORDER)
    c.rect(col1_x, y - img_h, COL_W, img_h, fill=1, stroke=1)
    c.setFillColor(MID_GREY)
    c.setFont("Helvetica", 8)
    c.drawCentredString(col1_x + COL_W / 2, y - img_h / 2 - 4, "[Product Image]")
    y -= img_h + 8

    # ── A. Product Description ─────────────────────────────────────────────
    y = _section_label(c, col1_x, y, "A.")
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(DARK_GREY)
    c.drawString(col1_x + 18, y, "Product Description:")
    y -= 12
    y = _body_text(c, col1_x + 16, y, p.get("description", ""), COL_W - 16, italic=True, size=7.5)
    y -= 6

    # ── B. Ingredients ─────────────────────────────────────────────────────
    y = _section_label(c, col1_x, y, "B.")
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(DARK_GREY)
    c.drawString(col1_x + 18, y, "Ingredients:")
    y -= 12
    y = _ingredients_text(c, col1_x + 16, y, p.get("ingredients", {}), COL_W - 16)

    # ════ Column 2 ══════════════════════════════════════════════════════════
    y2 = y_top

    # ── C. Cheese / extra ingredients (continuation) ───────────────────────
    for extra_key, extra_label in p.get("extra_ingredients", {}).items():
        y2 = _mini_ingredients_block(c, col2_x, y2, extra_label, extra_key, COL_W)

    y2 -= 8

    # ── D. Special Diet Modification ──────────────────────────────────────
    y2 = _section_label(c, col2_x, y2, "D.")
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(DARK_GREY)
    c.drawString(col2_x + 18, y2, "Special Diet Modification:")
    y2 -= 12
    y2 = _body_text(c, col2_x + 16, y2, p.get("special_diet", ""), COL_W - 16, size=7.5)
    y2 -= 10

    # ── E. Nutrition Facts table ───────────────────────────────────────────
    y2 = _section_label(c, col2_x, y2, "E.")
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(DARK_GREY)
    c.drawString(col2_x + 18, y2, "Nutrition Facts")
    y2 -= 6
    y2 = _nutrition_table(c, col2_x, y2, p.get("nutrition", {}), p.get("product_name", ""), COL_W)

    # ════ Column 3 ══════════════════════════════════════════════════════════
    y3 = y_top

    # ── F. Allergen Declaration ────────────────────────────────────────────
    y3 = _section_label(c, col3_x, y3, "F.")
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(DARK_GREY)
    c.drawString(col3_x + 18, y3, "Allergen Declaration:")
    y3 -= 12
    y3 = _body_text(c, col3_x + 16, y3, p.get("allergen_text", ""), COL_W - 16, size=8)
    y3 -= 10

    # Allergen grid
    y3 = _allergen_grid(c, col3_x, y3, p.get("allergens", {}), COL_W)
    y3 -= 12

    # Legend
    y3 = _allergen_legend(c, col3_x, y3, COL_W)

    # ── REVIEWED stamp ────────────────────────────────────────────────────
    stamp_cx = col3_x + COL_W - 44
    stamp_cy = MARGIN + 28
    c.saveState()
    c.translate(stamp_cx, stamp_cy)
    c.rotate(15)
    c.setStrokeColor(colors.HexColor("#CC2200"))
    c.setLineWidth(2.5)
    c.roundRect(-44, -16, 88, 32, 5, fill=0, stroke=1)
    c.setFont("Helvetica-Bold", 16)
    c.setFillColor(colors.HexColor("#CC2200"))
    c.drawCentredString(0, -6, "REVIEWED")
    c.restoreState()

    c.showPage()


# ─────────────────────────────────────────────────────────────────────────────
#  Drawing helpers
# ─────────────────────────────────────────────────────────────────────────────

def _section_label(c, x, y, label):
    """Draw orange circle with bold section letter, return same y."""
    r = 7
    cx = x + r
    cy = y + 2
    c.setFillColor(ORANGE)
    c.circle(cx, cy, r, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(cx, cy - 3, label.rstrip("."))
    return y


def _body_text(c, x, y, text, max_w, italic=False, size=8):
    font = "Helvetica-Oblique" if italic else "Helvetica"
    c.setFont(font, size)
    c.setFillColor(DARK_GREY)
    for line in _wrap_text(text, x, max_w, c, font, size):
        c.drawString(x, y, line)
        y -= size + 2
    return y


def _ingredients_text(c, x, y, ingredients: dict, max_w):
    """
    ingredients = {"Salsa, Sour Cream": "(Milk, Cream...)", "Beef": "(Dry onion...)", ...}
    Bold keys, italic values inline.
    """
    size = 7.5
    line_h = size + 2
    c.setFillColor(DARK_GREY)

    full_text = ""
    for key, val in ingredients.items():
        full_text += f"**{key}** {val}  "

    # Simple approach: draw segments
    segments = []
    for key, val in ingredients.items():
        segments.append(("bold", key + " "))
        segments.append(("italic", val + "  "))

    # Word-wrap across segments
    words_with_style = []
    for style, text in segments:
        for word in text.split():
            words_with_style.append((style, word))

    line_words = []
    line_w = 0
    space_w_b = c.stringWidth(" ", "Helvetica-Bold", size)
    space_w_i = c.stringWidth(" ", "Helvetica-Oblique", size)

    def flush_line(words, cur_y):
        cx = x
        for st, wd in words:
            font = "Helvetica-Bold" if st == "bold" else "Helvetica-Oblique"
            c.setFont(font, size)
            c.drawString(cx, cur_y, wd)
            cx += c.stringWidth(wd + " ", font, size)
        return cur_y - line_h

    for style, word in words_with_style:
        font = "Helvetica-Bold" if style == "bold" else "Helvetica-Oblique"
        w = c.stringWidth(word + " ", font, size)
        if line_w + w > max_w and line_words:
            y = flush_line(line_words, y)
            line_words = []
            line_w = 0
        line_words.append((style, word))
        line_w += w

    if line_words:
        y = flush_line(line_words, y)

    return y


def _mini_ingredients_block(c, x, y, label, text, col_w):
    size = 7.5
    c.setFont("Helvetica-Bold", size)
    c.setFillColor(DARK_GREY)
    # Label bold, text italic
    c.drawString(x, y, label)
    y -= size + 2
    c.setFont("Helvetica-Oblique", size)
    for line in _wrap_text(text, x, col_w, c, "Helvetica-Oblique", size):
        c.drawString(x, y, line)
        y -= size + 2
    return y - 4


def _nutrition_table(c, x, y, nutrition: dict, product_name: str, col_w):
    tbl_w = col_w - 4
    x += 2

    # Header bar — wrap product name so it never gets truncated
    c.setFont("Helvetica-Bold", 8)
    name_lines = _wrap_text(product_name, x + 4, tbl_w - 8, c, "Helvetica-Bold", 8)
    line_h = 10
    bar_h = max(18, len(name_lines) * line_h + 8)
    c.setFillColor(TABLE_HEADER)
    c.rect(x, y - bar_h, tbl_w, bar_h, fill=1, stroke=0)
    c.setFillColor(colors.white)
    text_y = y - (bar_h - len(name_lines) * line_h) / 2 - line_h + 3
    for line in name_lines:
        c.drawCentredString(x + tbl_w / 2, text_y, line)
        text_y -= line_h
    y -= bar_h

    row_h = 11
    c.setFont("Helvetica", 7)
    c.drawString(x + 4, y - row_h + 3, "1 serving of this meal contains:")
    c.setStrokeColor(BORDER)
    c.line(x, y - row_h, x + tbl_w, y - row_h)
    y -= row_h

    # Rows
    rows = list(nutrition.items())
    for i, (label, val) in enumerate(rows):
        bg = TABLE_ALT if i % 2 == 0 else colors.white
        c.setFillColor(bg)
        c.rect(x, y - row_h, tbl_w, row_h, fill=1, stroke=0)
        c.setStrokeColor(BORDER)
        c.line(x, y - row_h, x + tbl_w, y - row_h)

        bold = label in ("Calories",)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 7.5 if bold else 7)
        c.setFillColor(DARK_GREY)
        c.drawString(x + 4, y - row_h + 3, label)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 7.5 if bold else 7)
        c.drawRightString(x + tbl_w - 4, y - row_h + 3, str(val))
        y -= row_h

    # Outer border
    c.setStrokeColor(DARK_GREY)
    c.setLineWidth(0.8)
    total_h = (len(rows) + 1) * row_h + bar_h
    c.rect(x, y, tbl_w, total_h, fill=0, stroke=1)
    c.setLineWidth(1)

    # Footer note
    y -= 4
    c.setFont("Helvetica", 6)
    c.setFillColor(MID_GREY)
    note = ("Adults and youth (ages 13 and older) need an average of 2,000 calories a day "
            "and children (ages 4 to 12) need an average of 1,500 calories a day. "
            "However, individual needs vary.")
    for line in _wrap_text(note, x, tbl_w, c, "Helvetica", 6):
        c.drawString(x, y, line)
        y -= 8

    return y - 4


def _allergen_grid(c, x, y, allergens: dict, col_w):
    """
    allergens = {"MILK": "present", "FISH": "may_contain", "EGGS": None, ...}
    present     → red checkmark circle
    may_contain → blue/grey checkmark circle
    None / absent → greyed icon, no mark
    """
    import os
    ICONS_DIR = os.path.join(os.path.dirname(__file__), "icons")

    ALLERGEN_LIST = [
        ("MILK",                   "milk.png"),
        ("FISH",                   "fish.png"),
        ("EGGS",                   "eggs.png"),
        ("SESAME",                 "sesame.png"),
        ("MUSTARD",                "mustard.png"),
        ("SOY",                    "soy.png"),
        ("PEANUT",                 "peanut.png"),
        ("SULPHITES",              "sulphite.png"),
        ("TREE NUTS",              "tree_nuts.png"),
        ("WHEAT\n(GLUTEN)",        "wheat.png"),
        ("CRUSTACEANS/\nMOLLUSKS","crustaceans.png"),
    ]

    cell_w = col_w / 2 - 4
    cell_h = 44
    cols   = 2
    cx = x + 4
    icon_size = 22

    for i, (name, icon_file) in enumerate(ALLERGEN_LIST):
        col    = i % cols
        row    = i // cols
        cell_x = cx + col * (cell_w + 4)
        cell_y = y - row * cell_h

        status = allergens.get(name.replace("\n", ""), None)

        # Cell background
        c.setFillColor(GREY_BG)
        c.setStrokeColor(BORDER)
        c.roundRect(cell_x, cell_y - cell_h + 4, cell_w, cell_h - 4, 3, fill=1, stroke=1)

        # PNG icon — greyed out when no status
        icon_path = os.path.join(ICONS_DIR, icon_file)
        if os.path.exists(icon_path):
            icon_x = cell_x + (cell_w - icon_size) / 2
            icon_y = cell_y - cell_h + 4 + (cell_h - 4 - icon_size - 10)
            if not status:
                c.saveState()
                c.setFillColorRGB(0.7, 0.7, 0.7)
            c.drawImage(icon_path, icon_x, icon_y, icon_size, icon_size,
                        preserveAspectRatio=True, mask="auto")
            if not status:
                c.restoreState()

        # Name
        c.setFont("Helvetica-Bold", 6)
        c.setFillColor(MID_GREY if not status else DARK_GREY)
        for j, part in enumerate(name.split("\n")):
            c.drawCentredString(cell_x + cell_w / 2, cell_y - cell_h + 10 - j * 7, part)

        # Status badge
        if status == "present":
            _draw_badge(c, cell_x + cell_w - 10, cell_y - 4, colors.HexColor("#CC0000"))
        elif status == "may_contain":
            _draw_badge(c, cell_x + cell_w - 10, cell_y - 4, colors.HexColor("#4472C4"), hollow=True)

    rows_used = (len(ALLERGEN_LIST) + 1) // cols
    return y - rows_used * cell_h - 8


def _draw_badge(c, bx, by, colour, hollow=False):
    r = 6
    if hollow:
        c.setFillColor(colors.white)
        c.setStrokeColor(colour)
        c.circle(bx, by, r, fill=1, stroke=1)
        c.setFillColor(colour)
    else:
        c.setFillColor(colour)
        c.circle(bx, by, r, fill=1, stroke=0)
        c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(bx, by - 3, "✓")


def _allergen_legend(c, x, y, col_w):
    c.setFont("Helvetica", 6.5)
    c.setFillColor(MID_GREY)
    c.drawString(x + 4, y, "LEGEND:")

    # Present
    _draw_badge(c, x + 50, y + 3, colors.HexColor("#CC0000"))
    c.drawString(x + 60, y, "- Allergen is present.")

    y -= 10
    # May contain
    _draw_badge(c, x + 50, y + 3, colors.HexColor("#4472C4"), hollow=True)
    c.setFont("Helvetica", 6)
    lines = _wrap_text(
        "- this product does not contain the allergen; however, it may have "
        "come in contact with equipment used to prepare products containing the allergen.",
        x + 60, col_w - 60, c, "Helvetica", 6
    )
    for line in lines:
        c.drawString(x + 60, y, line)
        y -= 8
    return y


def _wrap_text(text, x, max_w, c, font, size):
    """Break text into lines that fit within max_w."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        if c.stringWidth(test, font, size) <= max_w:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ─────────────────────────────────────────────────────────────────────────────
#  Sample product — mirrors the image data
# ─────────────────────────────────────────────────────────────────────────────

SAMPLE_PRODUCT = {
    "product_name": "Barburrito's Taco with Chips and Salsa",
    "description": (
        "Each taco is served on a soft 5\" tortilla and loaded with crisp lettuce, "
        "shredded cheese, chopped tomatoes, and a dollop of sour cream. Comes with your "
        "choice of Halal Chicken, Seasoned Beef, or Spiced Bean filling. Paired with a "
        "generous handful of crunchy tortilla chips and a side of salsa or dip."
    ),
    "ingredients": {
        "Salsa, Sour Cream": "(Milk, Cream, Skim milk powder, Modified corn starch, Guar gum, "
                             "Carrageenan, Locust bean gum, Sodium citrate, Bacterial culture, Microbial enzyme),",
        "Beef": "(Dry onion, green bell peppers, garlic, spices and herbs, maltodextrin, corn starch, "
                "citric acid, sugar, disodium guanylate & inosinate, calcium silicate, xanthan gum, silicon dioxide, caramel (sulphites)),",
        "Whole Wheat Tortilla": "(Water, Ground white corn flour, Fumaric acid, Sodium propionate, "
                                "Guar gum, Cellulose gum, Potassium sorbate, Enzyme),",
        "Chips": "(Stone ground corn, water, propionic acid, sodium propionate, Red #40, FD & C Blue #1, FD & C Blue #2, sodium benzoate, calcium hydroxide),",
    },
    "extra_ingredients": {
        "Cheese (Water, Palm and/or Interesterified Soybean Oil, Modified Food Starch, Casein, "
        "American Cheese, Potato Starch, Salt, Natural Flavor, Sodium Aluminum Phosphate, "
        "Sodium Phosphate, Corn Starch, Lactic Acid, Whey, Sorbic Acid, Artificial Color, Anti-Caking Blend),": "Cheese",
        "Lettuce, Tomato": "Lettuce, Tomato",
    },
    "special_diet": (
        "Gluten free-option available - Wheat tortilla can be substituted with Gluten Free Tortilla "
        "(made from Water, Modified food starch (corn starch, tapioca starch), Rice flour, Soy flour, "
        "Dextrose, Soybean oil, Milled chia seed, Yeast, Contains 2% or less of the following: "
        "potato starch, xanthan gum, salt, rice starch, Maltodextrin, Polyglycerol esters of fatty "
        "acids (emulsifier), Mono and diglycerides, Fumaric acid, Calcium propionate (to maintain "
        "freshness), Baking powder (sodium acid pyrophosphate, sodium bicarbonate, corn starch, "
        "monocalcium phosphate)"
    ),
    "nutrition": {
        "Calories":       233,
        "Fat":            "9 g",
        "Saturated fat":  "3 g",
        "Trans Fats":     "0 g",
        "Carbohydrates":  "29 g",
        "Protein":        "9 g",
        "Cholesterol":    "15 mg",
        "Sodium":         "300 mg",
        "Potassium":      "N/A",
        "Calcium":        "N/A",
        "Iron":           "N/A",
    },
    "allergen_text": (
        "Contains milk/dairy, soy and wheat. "
        "May contain crustacean/mollusks and sulphites"
    ),
    "allergens": {
        # "present" = red badge, "may_contain" = blue badge, omit = no badge
        "MILK":                  "present",
        "FISH":                  None,
        "EGGS":                  None,
        "SESAME":                None,
        "MUSTARD":               None,
        "SOY":                   "present",
        "PEANUT":                None,
        "SULPHITES":             "may_contain",
        "TREE NUTS":             None,
        "WHEAT(GLUTEN)":         "present",
        "CRUSTACEANS/MOLLUSKS":  "may_contain",
    },
}


# ─────────────────────────────────────────────────────────────────────────────
#  CLI test
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    generate_product_pdf(SAMPLE_PRODUCT, "/mnt/user-data/outputs/product_info_sheet.pdf")
    print("Done.")