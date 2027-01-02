# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""What the browser has to know about a material, told by its name alone: how it shines in the full version, and its one colour in the simple one.

of("brass.004") -> rough 0 to 1, metal 0 to 1, touch (the fine surface it gets close up: 0 none, 1 clay, 2 cloth, 3 stone, wood and plaster), fire (the flames and embers, which flicker), colour, lit (it shines by itself).
"""
import functools, os, re

PICTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../models/pub/pictures")
COLOUR = {"ash": (112, 106, 100), "attic boards": (114, 101, 86), "bark": (78, 56, 42), "beam": (84, 66, 52), "bedroom boards": (146, 106, 70), "blown glass": (234, 236, 228), "brass": (196, 150, 82), "pencil wood": (222, 184, 132), "brick, cellar": (132, 92, 68), "brick, fire": (150, 96, 54), "brick, london": (172, 142, 98), "brick, red": (142, 64, 44), "bristles": (196, 168, 118), "butcher block": (180, 132, 86), "carcass": (70, 44, 30), "chairs": (138, 90, 54), "chairs, dark": (64, 44, 32), "chairs, pale": (188, 152, 108), "clay bark": (118, 48, 34), "clay embers": (206, 62, 24), "clay fire": (246, 128, 26), "clay swirl": (184, 160, 130), "cones": (92, 64, 44), "copper": (196, 112, 76), "cut end": (196, 150, 98), "cut wood": (188, 144, 96), "earth": (70, 56, 44), "elm boards": (112, 80, 54), "frosted light": (255, 224, 180), "flap": (128, 84, 50), "globe": (86, 122, 130), "hull": (104, 62, 42), "iron": (62, 62, 66), "mahogany": (98, 46, 32), "mast": (154, 120, 84), "oak, dark": (92, 62, 42), "oak, old": (118, 78, 48), "pale ash": (204, 174, 132), "oar": (172, 122, 78), "old mirror": (168, 180, 184), "old staves": (122, 82, 54), "painted boards": (196, 188, 172), "pine": (206, 160, 104), "roof boards": (112, 86, 62), "round top": (118, 72, 42), "rubber": (40, 40, 43), "seat": (138, 90, 54), "somebody is home": (255, 198, 124), "spruce": (190, 150, 102), "stair treads": (98, 66, 44), "steel": (168, 172, 178), "step ladder": (172, 130, 86), "straw": (222, 190, 126), "table top": (118, 72, 42), "thin glass": (236, 226, 206), "towers": (60, 76, 96), "trunk wood": (112, 76, 50), "walnut": (90, 50, 32), "wicker": (156, 116, 70), "white bristles": (236, 230, 214)}
# what it is called -> rough, metal, touch. The first that fits counts
LOOKS = [(r"old mirror", .06, 1., 0), (r"gilding|old gold|gold", .30, .9, 0), (r"brass|tap button", .26, .9, 0), (r"copper", .28, .9, 0), (r"chrome|aluminium", .14, 1., 0), (r"steel paint|paint|front door|arch doors|panelling|cream|cooler|fridge|gas bottle|extinguisher|tool box|old drum|drum orange|tin|suitcase|trunk|hull|washstand|name board|old sign|woodwork|doors|shop front|pub front", .42, 0., 3), (r"steel|pewter|lead", .30, .9, 0), (r"iron|japanned|black frame|crane", .46, .35, 0),
         (r"enamel|\brange\b", .18, 0., 0), (r"china|milk glass|marble \(|white enamel|bath enamel", .12, 0., 0), (r"glazed tile|border tile|tile", .20, 0., 0), (r"glass|bottle|phone|dark room|lens|record|ebony|eye|scope", .06, 0., 0), (r"ketchup|tomato|pickles|gherkin|slice|onions?|bitter|stout|stock|tea$|tea \(|coffee|liquid", .14, 0., 0), (r"quarry", .30, 0., 3), (r"flagstone|stone|granite|hearth|pavement|setts|road|coping|slate", .58, 0., 3),
         (r"leather|strap|boots|velvet chair|slipper|wellington", .44, 0., 1), (r"plastic|keys|ivory|parcel tape|circuit|cable", .36, 0., 0), (r"round top|table top|bar top|walnut|mahogany|piano", .30, 0., 3), (r"chairs|seat|oak|butcher|stair|\boar\b|globe", .42, 0., 3), (r"elm|boards|mast|beam|pine|spruce|ladder|staves|wood|carved|crate|trunk|bark|cones|wicker|straw|cork|cardboard|rope|string|rigging", .62, 0., 3),
         (r"wax|cheese|soap|bun|chips|patty|crisp|egg|toast|bread|duck|beak|clay|ball|potato|dough|filling|burger", .48, 0., 1), (r"brick|plaster|ceiling|wall|emulsion|stucco|mortar|ash|earth|soot|moss|chalk|terracotta|pot", .84, 0., 3), (r"picture|paper|card|map|blue print|label|printed|print|cover|bookcloth|envelope|box|bag", .62, 0., 0)]
LIT = r"bulb|strip|\bled\b|light|neon|\bglow\b|\bring\b|dial|\bgas \(|mica|spark|heat lamp|oven window|projector|small (red|green)|somebody is home|hologram|floor line|flame"


def numbers(name): return next(([float(v) for v in q.split(",")] for q in re.findall(r"\(([\d.,\s]+)\)", name) if q.count(",") == 2), None)


@functools.lru_cache(maxsize=None)
def average(file):
    from PIL import Image
    im = Image.open(os.path.join(PICTURES, file)).convert("RGB").resize((8, 8)).resize((1, 1)); return im.getpixel((0, 0))


@functools.lru_cache(maxsize=None)
def of(name):
    n = re.sub(r"\.\d{3}$", "", name); c = numbers(n); tail = re.search(r" (\d+(?:\.\d+)?)$", n); tail = float(tail.group(1)) if tail else None; short = re.sub(r" \(.*| \d.*| None.*", "", n); lit = bool(re.search(LIT, n)) and "led off" not in n and not n.startswith("ceiling"); pic = re.match(r"picture (\S+\.png)", n)
    if n.startswith("clay fire") or n.startswith("clay embers"): rough, metal, touch = .52, 0., 1
    else:
        rough, metal, touch = next((q[1:] for q in LOOKS if re.search(q[0], n)), (.62, 0., 1))
        if n.endswith("None") or re.search(r"\) \(\d+, \d+, \d+\)$", n) and "tile" not in n: rough, metal, touch = .95, 0., 2
        elif tail is not None and .05 < tail < 1 and not lit and not pic: rough = tail
    if c is None: c = next((v for k, v in sorted(COLOUR.items(), key=lambda q: -len(q[0])) if short == k or short.startswith(k)), None)
    if c is None and pic:
        try: c = average(pic.group(1))
        except Exception: c = (170, 160, 140)
    return dict(rough=min(1., max(.04, rough)), metal=metal, touch=0 if lit else touch, fire=int(n.startswith(("clay fire", "clay embers", "flame"))), colour=tuple(int(min(255, max(0, v))) for v in (c or (150, 130, 110))), lit=lit or bool(pic and tail and tail >= 1), known=c is not None)
