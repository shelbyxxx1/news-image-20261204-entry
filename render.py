from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parent
SIZE = 1024
SCALE = 3
PAPER = "#f7f2e7"
INK = "#16233f"
GOLD = "#b8860b"
RED = "#9b2226"
SEA = "#5b7186"
RULE = "#c9c1af"
PALE = "#eee7d8"
WHITE = "#fffdf8"

FONT_FILES = {
    "masthead": ("NotoSerifDisplay-Black.ttf", "DejaVuSerif-Bold.ttf"),
    "headline": ("NotoSerifDisplay-Bold.ttf", "DejaVuSerif-Bold.ttf"),
    "card": ("NotoSerifDisplay-CondensedBold.ttf", "DejaVuSerif-Bold.ttf"),
    "body": ("NotoSans-Condensed.ttf", "DejaVuSans.ttf"),
    "label": ("NotoSans-CondensedBold.ttf", "DejaVuSans-Bold.ttf"),
    "brief": ("NotoSans-ExtraCondensed.ttf", "DejaVuSans.ttf"),
    "briefbold": ("NotoSans-ExtraCondensedBold.ttf", "DejaVuSans-Bold.ttf"),
}


@lru_cache(maxsize=None)
def font(family, size):
    preferred, fallback = FONT_FILES[family]
    options = (
        Path("/usr/share/fonts/truetype/noto") / preferred,
        Path("/usr/share/fonts/truetype/dejavu") / fallback,
    )
    for candidate in options:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), round(size * SCALE))
    raise FileNotFoundError(f"No installed font for {family}: {options}")


def width(text, family, size):
    return font(family, size).getlength(text) / SCALE


def wrap(text, limit, family, size, balanced=False):
    result = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}" if current else word
        if width(candidate, family, size) <= limit:
            current = candidate
        else:
            if not current or width(word, family, size) > limit:
                raise ValueError(f"Word does not fit: {word!r}")
            result.append(current)
            current = word
    if current:
        result.append(current)
    if balanced and len(result) == 2:
        words = text.split()
        candidates = []
        for split in range(1, len(words)):
            first = " ".join(words[:split])
            second = " ".join(words[split:])
            first_width = width(first, family, size)
            second_width = width(second, family, size)
            if max(first_width, second_width) <= limit:
                candidates.append((abs(first_width - second_width), first, second))
        if candidates:
            result = list(min(candidates)[1:])
    return result


@dataclass(frozen=True)
class Story:
    number: int
    region: str
    field: str
    text: str
    headline: str = ""
    kicker_field: str = ""
    illustration: str = ""


STORIES = (
    Story(1, "EUROPE", "Disaster", "A gunpowder charge detonates at the Sarov research centre, birthplace of the Soviet atomic bomb; radiation levels are normal.", "Blast at Russia's nuclear arms lab kills five"),
    Story(2, "ASIA", "Unrest", "Police count 39 dead in Wamena; 69 hurt and 11,111 displaced after a hoax sparks days of riots.", "Papua unrest leaves 62 dead", "UNREST", "papua"),
    Story(3, "MIDDLE EAST", "War & security", "A missile hits a Saudi naval base; four Syrian officers die, the first proof Syrians serve there.", "Houthi strike kills Syrian navy chief", "WAR", "navy"),
    Story(4, "AMERICAS", "War & security", "Cuba scrambles jets over an airspace violation as a US fuel blockade squeezes the island.", "Mystery plane showers Havana with leaflets", "WAR", "havana"),
    Story(5, "AMERICAS", "Politics", "The exiled opposition leader returns after two years in Spain, greeted by crowds and Machado.", "Gonzalez comes home to Venezuela", "POLITICS", "caracas"),
    Story(6, "ASIA", "Disaster", "Months of tremors end in a 10 km ash column over Russia's far east.", "Shiveluch volcano erupts in Kamchatka", "DISASTER", "volcano"),
    Story(7, "AMERICAS", "Markets & business", "Unemployment holds near 4% as the Fed is expected to raise rates by a quarter point.", "US sheds 6,000 jobs in November", "MARKETS", "jobs"),
    Story(8, "AMERICAS", "Markets & business", "Sales miss targets ahead of a possible IPO; Trump defends chief Jensen Huang.", "OpenAI stalls; Nvidia slides 4%", "MARKETS", "chip"),
    Story(9, "SPORT", "Sport", "Sindarov leads Gukesh 5–3 with six games left in the world title match.", "Game 9 under way in Geneva", "CHESS", "chess"),
    Story(10, "EUROPE", "Politics", "The Kremlin insists a recording of a Burnham–Macron call is real; London and Paris call the claim 'a new low'."),
    Story(11, "EUROPE", "War & security", "Rubio tells NATO allies in private that Russia is not serious about a Ukraine peace deal."),
    Story(12, "EUROPE", "War & security", "Three Britons are charged over trying to enter the Sheffield Forgemasters steel plant."),
    Story(13, "EUROPE", "War & security", "Germany summons Russia's envoy and pledges more IRIS-T missiles after a drone hits its Kyiv embassy."),
    Story(14, "EUROPE", "Politics", "EU states agree a smaller asylum pool for 2027: 30,000 relocations or €600 million."),
    Story(15, "EUROPE", "Politics", "Vucic's party will boycott Serbia's 27 December presidential vote; the Student List leads."),
    Story(16, "EUROPE", "War & security", "Denmark signs up to France's nuclear deterrent while keeping French forces independent."),
    Story(17, "ASIA", "Politics", "India's upper house passes women's reservation and delimitation bills; the Lok Sabha grows to 850 seats."),
    Story(18, "AFRICA", "Politics", "Ethiopia's parliament votes to swap a parliamentary system for a presidential one."),
    Story(19, "EUROPE", "War & security", "Austria extends compulsory military service from six to nine months from January 2027."),
    Story(20, "ASIA", "Unrest", "Hundreds march in Yangon and Mandalay against the court's Rohingya genocide ruling."),
    Story(21, "AMERICAS", "Justice", "Mexico arrests four municipal presidents in Valle de Bravo, Villa Guerrero, Jilotzingo and Texcaltitlan."),
    Story(22, "ASIA", "Justice", "South Korea's top court upholds a five-year jail term for ex-first lady Kim Keon Hee."),
    Story(23, "AMERICAS", "Justice", "Ex-Trump adviser John Bolton is jailed for six months over classified material."),
    Story(24, "ASIA", "Justice", "Hong Kong influencer Abby Choi's ex-husband and in-laws are convicted of her murder."),
    Story(25, "AMERICAS", "Justice", "A second US judge blocks Trump's plan to build a giant arch."),
    Story(26, "AMERICAS", "Transport", "New York City will ban fast e-bikes after fatal crashes."),
    Story(27, "AMERICAS", "Politics", "Canada's Carney drops the 2030 climate target as his major-projects bill advances."),
    Story(28, "AMERICAS", "Markets & business", "Wall Street will launch all-night share trading."),
    Story(29, "WORLD", "Markets & business", "The number of billionaires hits a record high, a banking giant's count says."),
    Story(30, "AFRICA", "Markets & business", "The Botswana Star diamond will tour the world before it is cut up and auctioned."),
    Story(31, "AFRICA", "Tech", "TikTok removes migration content at Senegal's police request as hundreds die en route to the Canaries."),
    Story(32, "MIDDLE EAST", "Politics", "Iran hosts a summit of Eurasian neighbours as the US hails its sanctions campaign."),
    Story(33, "AMERICAS", "Tech", "Iran-linked hackers stole US inmates' data and used their tablets to send bomb threats to jails."),
    Story(34, "EUROPE", "War & security", "Russia strikes a shopping centre in Kyiv in a wave of deadly attacks."),
    Story(35, "WORLD", "Science", "Europe's Gaia telescope maps the Milky Way in its finest detail yet."),
    Story(36, "AMERICAS", "Disaster", "A magnitude 5.4 earthquake shakes the sea south of Unalaska, Alaska."),
)

LEAD_BULLETS = (
    "The blast hit a conventional-munitions workshop on Thursday evening and was first reported on Friday; the fire was quickly put out.",
    "The five dead were highly experienced staff, Rosatom's chief says; the site was isolated from any nuclear work.",
    "Sarov is a closed city, off limits even to most Russians — details come only from official statements.",
)

REGION_ORDER = ("ASIA", "MIDDLE EAST", "EUROPE", "AMERICAS", "AFRICA", "WORLD", "SPORT")
FIELD_ORDER = ("Disaster", "Politics", "War & security", "Unrest", "Markets & business", "Justice", "Tech", "Science", "Sport", "Transport")
EXPECTED_REGIONS = (6, 2, 10, 12, 3, 2, 1)
EXPECTED_FIELDS = (3, 8, 8, 2, 5, 5, 2, 1, 1, 1)

FIGURES = (
    ("5", "killed in the Sarov nuclear-centre blast"),
    ("62", "dead in the Papua unrest"),
    ("10", "km — the Shiveluch ash column"),
    ("6,000", "US jobs lost in November"),
    ("850", "seats in India's expanded Lok Sabha"),
    ("39", "dead in Wamena, Papua"),
)

DATE_CHECK = "DATE CHECK — Every item on this page happened, or was first reported, on Friday 4 December 2026. Nothing here is from an earlier day. Sources: BBC, Reuters, AP, CNN, The Wall Street Journal, The Guardian, Al Jazeera, ChessBase."

CONTINENTS = (
    ((-168, 71), (-144, 72), (-130, 68), (-114, 72), (-99, 68), (-91, 72), (-75, 65), (-61, 54), (-54, 48), (-67, 45), (-81, 25), (-88, 21), (-86, 16), (-78, 9), (-85, 9), (-98, 17), (-108, 29), (-118, 31), (-125, 49), (-138, 58), (-158, 58), (-168, 65)),
    ((-74, 60), (-48, 59), (-24, 78), (-43, 84), (-61, 81)),
    ((-81, 12), (-70, 12), (-62, 8), (-51, 4), (-35, -6), (-39, -19), (-49, -28), (-53, -39), (-67, -55), (-74, -49), (-76, -25), (-81, -4)),
    ((-18, 36), (-5, 37), (10, 36), (22, 32), (33, 32), (35, 23), (44, 12), (52, 12), (42, 1), (40, -15), (30, -34), (18, -35), (12, -24), (8, -4), (-4, 4), (-17, 15)),
    ((-10, 36), (-9, 44), (0, 45), (4, 51), (13, 55), (7, 59), (21, 71), (30, 70), (31, 60), (44, 67), (63, 70), (80, 73), (102, 77), (124, 72), (145, 73), (170, 66), (179, 57), (160, 60), (163, 53), (158, 49), (147, 54), (142, 47), (134, 42), (129, 38), (125, 29), (118, 24), (108, 19), (105, 10), (99, 9), (98, 20), (91, 22), (81, 9), (75, 7), (69, 22), (57, 25), (54, 17), (45, 12), (36, 29), (30, 37), (27, 42), (16, 40), (12, 45), (2, 43)),
    ((112, -11), (132, -11), (142, -18), (151, -25), (153, -34), (143, -39), (128, -34), (115, -35), (112, -24)),
    ((130, -3), (149, -5), (151, -10), (138, -9)),
    ((95, 5), (106, -6), (115, -8), (113, -4), (104, 0)),
    ((117, 7), (126, 10), (127, 0), (119, -4)),
    ((138, 33), (143, 44), (146, 43), (142, 34)),
    ((-8, 50), (-6, 59), (-2, 58), (1, 51)),
    ((46, -13), (51, -15), (48, -25), (44, -23)),
    ((166, -35), (179, -39), (172, -47), (166, -46)),
)

PINS = (
    (1, "Sarov", 43.3, 54.9, 22, -17),
    (2, "Wamena", 138.9, -4.1, 3, 13),
    (3, "Saudi naval base", 50.2, 26.8, 2, 20),
    (4, "Havana", -82.4, 23.1, -8, -6),
    (5, "Caracas", -66.9, 10.5, 6, 19),
    (6, "Kamchatka", 160.6, 56.7, -3, -20),
    (7, "Geneva", 6.1, 46.2, -22, -11),
    (8, "New York", -74.0, 40.7, -18, -19),
    (9, "New Delhi", 77.2, 28.6, 24, -4),
    (10, "Kyiv", 30.5, 50.5, -3, -38),
)


class Page:
    def __init__(self):
        self.image = Image.new("RGB", (SIZE * SCALE, SIZE * SCALE), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.text_boxes = []
        self.story_numbers = []
        self.map_numbers = []

    def rectangle(self, box, fill=None, outline=None, stroke=1):
        self.draw.rectangle(tuple(round(value * SCALE) for value in box), fill=fill, outline=outline, width=max(1, round(stroke * SCALE)))

    def line(self, points, fill=RULE, stroke=0.65):
        self.draw.line([(round(point_x * SCALE), round(point_y * SCALE)) for point_x, point_y in points], fill=fill, width=max(1, round(stroke * SCALE)))

    def circle(self, center_x, center_y, radius, fill, outline=None, stroke=1):
        self.draw.ellipse(((center_x - radius) * SCALE, (center_y - radius) * SCALE, (center_x + radius) * SCALE, (center_y + radius) * SCALE), fill=fill, outline=outline, width=max(1, round(stroke * SCALE)))

    def text(self, text, position_x, position_y, family="body", size=11, fill=INK, align="left", limit=None):
        if size < 11:
            raise ValueError("Text must be at least 11 px")
        selected = font(family, size)
        measured = width(text, family, size)
        if limit is not None and measured > limit + 0.05:
            raise ValueError(f"Text too wide ({measured:.2f} > {limit}): {text}")
        left = position_x - measured / 2 if align == "center" else position_x - measured if align == "right" else position_x
        box = self.draw.textbbox((left * SCALE, position_y * SCALE), text, font=selected, anchor="lt")
        normalized = tuple(value / SCALE for value in box)
        if min(normalized[:2]) < 19.5 or max(normalized[2:]) > 1004.5:
            raise ValueError(f"Text outside margin: {text!r}: {normalized}")
        self.draw.text((left * SCALE, position_y * SCALE), text, font=selected, fill=fill, anchor="lt")
        self.text_boxes.append((text, normalized))
        return normalized[3]

    def paragraph(self, text, position_x, position_y, limit, family="body", size=11, leading=12, fill=INK, bottom=None, align="left", balanced=False):
        lines = wrap(text, limit, family, size, balanced)
        actual_bottom = position_y
        for index, line in enumerate(lines):
            actual_bottom = self.text(line, position_x, position_y + index * leading, family, size, fill, align, limit)
        if bottom is not None and actual_bottom > bottom + 0.1:
            raise ValueError(f"Paragraph overflows by {actual_bottom - bottom:.2f}px: {text!r}")
        return position_y + len(lines) * leading


def chips(page, labels, top, family, tint=False):
    sizes = [width(label, family, 11) for label in labels]
    free = 976 - sum(sizes)
    if free < 0:
        raise ValueError(f"Count bar too wide by {-free}px")
    gap = free / (len(labels) - 1)
    position = 24
    for index, (label, measured) in enumerate(zip(labels, sizes)):
        if tint:
            page.rectangle((position - 3, top - 2, position + measured + 3, top + 12), PALE)
        page.text(label, position, top, family, 11)
        if index < len(labels) - 1:
            page.circle(position + measured + gap / 2, top + 4.5, 0.9, GOLD)
        position += measured + gap


def illustration(kind, box):
    x0, y0, x1, y1 = box
    canvas = Image.new("RGB", (round((x1 - x0) * SCALE), round((y1 - y0) * SCALE)))
    draw = ImageDraw.Draw(canvas)
    scale_x = canvas.width / 240
    scale_y = canvas.height / 36

    def polygon(points, color):
        draw.polygon([(round(point_x * scale_x), round(point_y * scale_y)) for point_x, point_y in points], fill=color)

    def rectangle(coords, color):
        left, top, right, bottom = coords
        draw.rectangle((left * scale_x, top * scale_y, right * scale_x, bottom * scale_y), fill=color)

    def ellipse(coords, color):
        left, top, right, bottom = coords
        draw.ellipse((left * scale_x, top * scale_y, right * scale_x, bottom * scale_y), fill=color)

    def line(points, color, thickness=1):
        draw.line([(point_x * scale_x, point_y * scale_y) for point_x, point_y in points], fill=color, width=max(1, round(thickness * scale_y)))

    if kind == "papua":
        rectangle((0, 0, 240, 36), "#dce3d5")
        polygon(((0, 27), (45, 2), (91, 29), (130, 8), (171, 31), (208, 11), (240, 30), (240, 36), (0, 36)), "#778a72")
        polygon(((0, 34), (48, 19), (91, 33), (160, 21), (240, 34), (240, 36), (0, 36)), "#465c55")
        for index in range(16):
            center = 12 + index * 14
            ellipse((center - 2.6, 23 - index % 3, center + 2.6, 29 - index % 3), INK)
            rectangle((center - 3, 29 - index % 3, center + 3, 36), RED if index % 3 == 0 else INK)
        line(((150, 24), (150, 6)), INK)
        polygon(((151, 6), (169, 8), (151, 15)), "#d4b168")
    elif kind == "navy":
        rectangle((0, 0, 240, 36), "#c7d3d7")
        rectangle((0, 24, 240, 36), SEA)
        polygon(((34, 26), (48, 33), (173, 33), (189, 24)), INK)
        rectangle((78, 14, 145, 25), INK)
        rectangle((105, 7, 126, 16), INK)
        line(((116, 2), (116, 10)), INK, 2)
        polygon(((191, 5), (195, 15), (207, 11), (201, 22), (212, 26), (197, 27), (194, 36), (186, 26), (174, 29), (182, 20), (178, 12), (189, 15)), "#d88a37")
        line(((230, 2), (205, 12)), WHITE, 2)
        line(((13, 29), (32, 29)), "#d6e1e3")
    elif kind == "havana":
        rectangle((0, 0, 240, 36), "#c7ddda")
        for left, high, color in ((0, 15, "#c7a184"), (25, 11, "#b57d6a"), (53, 18, "#d9bc79"), (87, 13, "#91a598"), (117, 20, "#c7a184"), (156, 16, "#e0c394"), (198, 22, "#ae8678")):
            rectangle((left, 36 - high, left + 27, 36), color)
            for window in range(2):
                rectangle((left + 5 + window * 10, 38 - high, left + 8 + window * 10, 42 - high), INK)
        polygon(((76, 10), (117, 8), (135, 3), (142, 3), (132, 9), (158, 10), (168, 7), (172, 8), (168, 13), (134, 14), (143, 20), (136, 20), (118, 13), (78, 13)), INK)
        for left, top in ((105, 21), (139, 27), (171, 21), (191, 15), (79, 27)):
            polygon(((left, top), (left + 5, top - 1), (left + 6, top + 3), (left + 1, top + 4)), WHITE)
    elif kind == "caracas":
        rectangle((0, 0, 240, 12), "#e4bc55")
        rectangle((0, 12, 240, 24), "#465f87")
        rectangle((0, 24, 240, 36), "#b95046")
        for index in range(15):
            center = 7 + index * 16
            ellipse((center - 3, 21, center + 3, 28), INK)
            polygon(((center - 4, 28), (center - 8, 22 - index % 3 * 2), (center - 10, 23 - index % 3 * 2), (center - 5, 33), (center - 5, 36), (center + 5, 36), (center + 5, 31), (center + 9, 23), (center + 7, 21), (center + 3, 28)), INK)
        for index in range(7):
            ellipse((91 + index * 7, 15 - abs(index - 3), 93 + index * 7, 17 - abs(index - 3)), WHITE)
    elif kind == "volcano":
        rectangle((0, 0, 240, 36), "#d5dfe3")
        polygon(((0, 36), (29, 20), (64, 35), (105, 10), (151, 36)), "#8fa1af")
        polygon(((63, 36), (116, 8), (139, 8), (186, 36)), "#526574")
        polygon(((98, 18), (116, 8), (139, 8), (155, 19), (136, 15), (128, 20), (119, 14)), WHITE)
        for coords in ((107, -2, 143, 10), (115, -11, 153, 6), (130, -9, 180, 7), (151, -5, 208, 10)):
            ellipse(coords, "#6b737d")
        line(((125, 8), (126, 2)), RED, 3)
        polygon(((176, 36), (211, 19), (240, 35), (240, 36)), "#9babb4")
    elif kind == "jobs":
        rectangle((0, 0, 240, 36), "#e6dec9")
        for index, high in enumerate((26, 29, 24, 21, 18, 12)):
            rectangle((15 + index * 35, 36 - high, 33 + index * 35, 36), "#b1a07b" if index < 5 else RED)
        line(((22, 5), (57, 3), (92, 7), (127, 10), (162, 15), (199, 25)), RED, 2)
        polygon(((193, 25), (203, 28), (203, 19)), RED)
    elif kind == "chip":
        rectangle((0, 0, 240, 36), "#d1ded5")
        for center in (21, 31, 41, 51, 61):
            line(((center, 1), (center, 8)), "#7d9c8b", 2)
            line(((center, 29), (center, 36)), "#7d9c8b", 2)
        for center in (12, 22):
            line(((5, center), (16, center)), "#7d9c8b", 2)
            line(((67, center), (83, center)), "#7d9c8b", 2)
        rectangle((15, 6, 68, 30), "#375d52")
        rectangle((22, 11, 61, 25), "#a9c6b4")
        for center in (98, 134, 170, 206):
            line(((center, 4), (center, 33)), "#bccbc1")
        line(((90, 7), (120, 12), (143, 9), (168, 20), (188, 18), (222, 31)), RED, 2.4)
        polygon(((214, 31), (225, 33), (224, 24)), RED)
    elif kind == "chess":
        rectangle((0, 0, 240, 36), "#cbd5df")
        for row in range(4):
            for column in range(13):
                if (row + column) % 2:
                    rectangle((column * 20, row * 10, column * 20 + 20, row * 10 + 10), "#b2bfcc")
        polygon(((64, 32), (68, 27), (72, 11), (66, 5), (78, 9), (86, 3), (94, 9), (106, 5), (100, 11), (104, 27), (109, 32)), WHITE)
        rectangle((61, 32, 111, 35), WHITE)
        polygon(((145, 33), (149, 28), (155, 17), (155, 11), (151, 11), (151, 8), (155, 8), (155, 3), (160, 3), (160, 8), (165, 8), (165, 11), (160, 11), (160, 17), (168, 28), (173, 33)), INK)
        rectangle((142, 33, 176, 36), INK)
    else:
        raise ValueError(kind)
    return canvas


def header(page):
    page.text("LATE EDITION · ALL THE NEWS OF ONE DAY ON ONE PAGE", 24, 20, "label", 11)
    page.text("No. 2026-338", 1000, 20, "label", 11, align="right")
    page.line(((24, 34), (1000, 34)), INK, 0.7)
    page.text("THE FRIDAY WORLD", 512, 37, "masthead", 79, align="center", limit=976)
    page.rectangle((24, 102, 1000, 126), INK)
    page.text("FRIDAY, 4 DECEMBER 2026 — 36 STORIES · 7 REGIONS · ONE PAGE", 512, 104, "label", 23, WHITE, "center", 950)
    regions = Counter(story.region for story in STORIES)
    fields = Counter(story.field for story in STORIES)
    assert tuple(regions[name] for name in REGION_ORDER) == EXPECTED_REGIONS
    assert tuple(fields[name] for name in FIELD_ORDER) == EXPECTED_FIELDS
    assert sum(regions.values()) == sum(fields.values()) == 36
    chips(page, [f"{name} {regions[name]}" for name in REGION_ORDER], 132, "label", True)
    chips(page, [f"{name} {fields[name]}" for name in FIELD_ORDER], 149, "brief")
    page.line(((24, 164), (1000, 164)), INK, 1.2)


def lead(page):
    page.story_numbers.append(1)
    page.rectangle((24, 171, 40, 185), RED)
    page.text("1", 32, 172, "label", 11, WHITE, "center")
    page.text("EUROPE · DISASTER — THE LEAD", 47, 172, "label", 11, RED)
    page.text(STORIES[0].headline, 24, 186, "headline", 44, limit=976)
    page.paragraph(STORIES[0].text, 24, 222, 976, "body", 12, 13, bottom=236)
    with Image.open(ROOT / "hero.png") as source:
        photo = ImageOps.fit(source.convert("RGB"), (462 * SCALE, 96 * SCALE), Image.Resampling.LANCZOS, centering=(0.5, 0.76))
    page.image.paste(photo, (24 * SCALE, 241 * SCALE))
    page.rectangle((24, 320, 210, 337), INK)
    page.text("GENERATED ILLUSTRATION · SAROV", 30, 324, "label", 11, WHITE, limit=176)
    page.line(((500, 241), (500, 337)))
    position = 241
    for text in LEAD_BULLETS:
        page.circle(514, position + 4.5, 1.8, GOLD)
        position = page.paragraph(text, 523, position, 477, "body", 12, 13, bottom=337) + 5
    page.line(((24, 343), (1000, 343)), INK, 0.8)
    return 349


def card(page, story, left, top, limit, height):
    page.story_numbers.append(story.number)
    image_box = (left, top, left + limit, top + 18)
    page.image.paste(illustration(story.illustration, image_box), (round(left * SCALE), round(top * SCALE)))
    page.text(f"{story.number} · {story.region} · {story.kicker_field}", left, top + 22, "label", 11, RED if story.number == 2 else SEA, limit=limit)
    position = page.paragraph(story.headline, left, top + 34.5, limit, "card", 18, 18.5, bottom=top + 71.5, balanced=True)
    page.paragraph(story.text, left, position + 1, limit, "body", 11, 11.5, bottom=top + height)


def cards(page, top):
    gap = 14
    limit = (976 - gap * 3) / 4
    row_height = 96
    row_gap = 6
    for index, story in enumerate(STORIES[1:9]):
        column = index % 4
        row = index // 4
        cell_left = 24 + column * (limit + gap)
        cell_top = top + row * (row_height + row_gap)
        card(page, story, cell_left, cell_top, limit, row_height)
        if column:
            page.line(((cell_left - gap / 2, cell_top), (cell_left - gap / 2, cell_top + row_height)))
    page.line(((24, top + row_height + row_gap / 2), (1000, top + row_height + row_gap / 2)))
    return top + 2 * row_height + row_gap


def figures(page, top):
    page.line(((24, top), (1000, top)), GOLD, 1.6)
    step = 976 / 6
    for index, (number, description) in enumerate(FIGURES):
        center = 24 + step * (index + 0.5)
        page.text(number, center, top + 6, "headline", 26, INK, "center")
        page.paragraph(description, center, top + 33, step - 12, "body", 11, 11.5, bottom=top + 56, align="center")
        if index:
            page.line(((24 + step * index, top + 8), (24 + step * index, top + 52)))
    page.line(((24, top + 58), (1000, top + 58)), INK, 0.8)
    return top + 65


def inside_polygon(longitude, latitude, polygon):
    inside = False
    previous_x, previous_y = polygon[-1]
    for current_x, current_y in polygon:
        if (current_y > latitude) != (previous_y > latitude):
            crossing = (previous_x - current_x) * (latitude - current_y) / (previous_y - current_y) + current_x
            if longitude < crossing:
                inside = not inside
        previous_x, previous_y = current_x, current_y
    return inside


def atlas(page, left, top, limit, bottom):
    page.text("WHERE IT HAPPENED", left, top, "label", 13, limit=limit)
    map_top = top + 39
    map_height = limit * 0.46

    def project(longitude, latitude):
        return left + (longitude + 180) / 360 * limit, map_top + (85 - latitude) / 145 * map_height

    for latitude in (-30, 0, 30, 60):
        start_x, line_y = project(-180, latitude)
        for offset in range(0, int(limit), 7):
            page.circle(start_x + offset, line_y, 0.3, RULE)
    for latitude in range(-55, 81, 5):
        for longitude in range(-175, 181, 5):
            if any(inside_polygon(longitude, latitude, polygon) for polygon in CONTINENTS):
                dot_x, dot_y = project(longitude, latitude)
                page.circle(dot_x, dot_y, 0.95, SEA)
    occupied = []
    for number, name, longitude, latitude, shift_x, shift_y in PINS:
        actual_x, actual_y = project(longitude, latitude)
        pin_x, pin_y = actual_x + shift_x, actual_y + shift_y
        radius = 8.1 if number < 10 else 9.1
        for other_x, other_y, other_radius in occupied:
            if (pin_x - other_x) ** 2 + (pin_y - other_y) ** 2 < (radius + other_radius + 1) ** 2:
                raise ValueError(f"Map pin overlaps another pin: {number} {name}")
        occupied.append((pin_x, pin_y, radius))
        page.line(((actual_x, actual_y), (pin_x, pin_y)), RED, 0.7)
        page.circle(actual_x, actual_y, 1.8, RED)
        page.circle(pin_x, pin_y, radius + 1.3, PAPER)
        page.circle(pin_x, pin_y, radius, RED)
        page.text(str(number), pin_x, pin_y - 4.5, "label", 11, WHITE, "center")
        page.map_numbers.append(number)
    key_top = map_top + map_height + 20
    page.line(((left, key_top - 7), (left + limit, key_top - 7)))
    for index, (number, name, *coordinates) in enumerate(PINS):
        column = index // 5
        row = index % 5
        position_x = left + column * (limit / 2 + 2)
        position_y = key_top + row * 16
        page.text(str(number), position_x, position_y, "label", 11, RED)
        page.text(name, position_x + 17, position_y, "body", 11, limit=limit / 2 - 18)
    page.paragraph("Pins are location keys, not story numbers.", left, key_top + 86, limit, "body", 11, 12, fill=SEA, bottom=bottom)


def brief_layout(limit):
    best = None
    for split in range(11, 17):
        groups = (STORIES[9:9 + split], STORIES[9 + split:])
        heights = []
        for group in groups:
            count = sum(len(wrap(f"{story.number} {story.region} — {story.text}", limit, "brief", 11)) for story in group)
            heights.append(count * 11.5 + max(0, len(group) - 1) * 1.4)
        candidate = (max(heights), split, groups, heights)
        if best is None or candidate[:2] < best[:2]:
            best = candidate
    return best


def briefs_and_atlas(page, top):
    bottom = 959
    chosen = None
    for left_width in range(572, 697, 4):
        column_width = (left_width - 14) / 2
        candidate = brief_layout(column_width)
        if candidate[0] <= bottom - top - 23:
            chosen = (left_width, column_width, candidate)
            break
    if chosen is None:
        diagnostic = brief_layout((696 - 14) / 2)
        raise ValueError(f"Briefs need {diagnostic[0]:.1f}px; only {bottom - top - 23:.1f}px available; section starts at {top}")
    left_width, column_width, (height, split, groups, heights) = chosen
    page.text("ALSO ON FRIDAY 4 DECEMBER", 24, top, "label", 13)
    for column, group in enumerate(groups):
        position = top + 23
        for story in group:
            text = f"{story.number} {story.region} — {story.text}"
            lines = wrap(text, column_width, "brief", 11)
            column_left = 24 + column * (column_width + 14)
            for line_index, text_line in enumerate(lines):
                page.text(text_line, column_left, position + line_index * 11.5, "brief", 11, limit=column_width)
            position += len(lines) * 11.5 + 1.4
            page.story_numbers.append(story.number)
        if position - 1.4 > bottom:
            raise ValueError("Brief column exceeds its frame")
    divider = 24 + left_width + 8
    page.line(((divider, top), (divider, bottom)))
    atlas_left = divider + 13
    atlas(page, atlas_left, top, 1000 - atlas_left, bottom)
    print(f"Briefs: {left_width}px left panel; columns {split}/{27 - split}; heights {heights[0]:.1f}/{heights[1]:.1f}px")


def date_check(page):
    page.rectangle((24, 967, 1000, 1004), PALE, RULE, 0.7)
    page.rectangle((24, 967, 28, 1004), GOLD)
    page.paragraph(DATE_CHECK, 37, 975, 950, "body", 11, 13, bottom=1000)


def verify_text_geometry(page):
    nonempty = [(text, box) for text, box in page.text_boxes if text.strip()]
    for index, (text, box) in enumerate(nonempty):
        for other_text, other_box in nonempty[index + 1:]:
            intersection_width = min(box[2], other_box[2]) - max(box[0], other_box[0])
            intersection_height = min(box[3], other_box[3]) - max(box[1], other_box[1])
            if intersection_width > 0.3 and intersection_height > 0.3:
                raise ValueError(f"Overlapping text: {text!r} and {other_text!r}")
    assert Counter(page.story_numbers) == Counter(range(1, 37))
    assert Counter(page.map_numbers) == Counter(range(1, 11))
    assert [story.number for story in STORIES] == list(range(1, 37))
    print(f"Text QA: {len(nonempty)} boxes; zero overlaps; all 36 stories once; map keys 1–10 once")
    print(f"Region total: {sum(EXPECTED_REGIONS)}; field total: {sum(EXPECTED_FIELDS)}; minimum type: 11 px")


def render():
    page = Page()
    header(page)
    grid_top = lead(page)
    grid_bottom = cards(page, grid_top)
    lower_top = figures(page, grid_bottom + 6)
    briefs_and_atlas(page, lower_top)
    date_check(page)
    verify_text_geometry(page)
    result = page.image.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    target = ROOT / "entry.png"
    result.save(target, format="PNG", optimize=True, compress_level=9)
    if target.stat().st_size > 1048576:
        result.save(target, format="JPEG", quality=82, optimize=True, progressive=False, subsampling=0)
    if target.stat().st_size > 1048576:
        raise ValueError("Rendered image exceeds the 1 MiB limit")
    with Image.open(target) as verified:
        assert verified.size == (1024, 1024)
        print(f"Output: {verified.format}, 1024 × 1024, {target.stat().st_size} bytes")


if __name__ == "__main__":
    render()
