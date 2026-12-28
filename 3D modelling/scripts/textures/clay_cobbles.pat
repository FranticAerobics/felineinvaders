# A street pressed out of clay, stone by stone, 1.4 m across. Change these first:
stones = 9             # stones across
joint  = 0.5           # half the width of the joints, in hundredths of the picture
soft   = 0.011         # how round the corners are
thumbs = 0.6           # share of the places where a thumb pressed
prints = 0.5           # how clearly the lines of the skin show there
sand, warm, pale, grey = "#cda983", "#bf8e62", "#dcc09a", "#ad9479"      # the clay of the stones
earth  = "#7d5c41"     # the clay they are pressed into

@pixel(units=100, out="gap own pick")
def laid(x, y):
    d, me = cells(x + 1.0 * noise(x, y, 9, 9, 11), y + 1.0 * noise(x, y, 9, 9, 12), 100 / stones, 3)      # laid by hand: no straight line anywhere
    return smoothstep(d, joint - 0.05 + 0.5 * rnd(me, 1, 5), joint + 0.05 + 0.5 * rnd(me, 1, 5)), rnd(floor(me * 99991), 2, 5), rnd(floor(me * 99991), 3, 5)

@pixel(units=100, out="press lines")                                              # flats of a thumb: ovals, each turned its own way, with the lines of the skin in it
def thumb(x, y):
    n, deep, ridge = 13, 0, 0
    s = 100 / n
    gx, gy = floor(x / s), floor(y / s)
    for i in range(-1, 2):
        for j in range(-1, 2):
            a, b = (gx + i + n) % n, (gy + j + n) % n
            if rnd(a * 31 + b, 1, 9) < thumbs:
                dx = x - (gx + i + 0.15 + 0.7 * rnd(a * 31 + b, 2, 9)) * s
                dy = y - (gy + j + 0.15 + 0.7 * rnd(a * 31 + b, 3, 9)) * s
                t = 6.283 * rnd(a * 31 + b, 4, 9)
                u, v = dx * cos(t) + dy * sin(t), dy * cos(t) - dx * sin(t)
                r = sqrt((u / 3.3) ** 2 + (v / 2.3) ** 2)
                here = smoothstep(r + 0.12 * noise(x, y, 2.5, 2.5, 41), 1.25, 0.35) * (0.4 + 0.6 * rnd(a * 31 + b, 5, 9))      # a shallow dish, no rim, some deeper than others
                if here > deep:
                    deep = here
                    ridge = 0.5 + 0.5 * sin(16 * sqrt((u + 2.4) ** 2 + (1.5 * v) ** 2) + 1.6 * noise(x, y, 3, 3, 40))
    return deep, ridge * deep

laying = laid()
marks = thumb()
body  = laying.gap.blur(soft).smoothstep(0.42, 0.62)                                   # the corners go round
dome  = (0.55 * laying.gap.blur(soft) + 0.45 * laying.gap.blur(soft * 2.2)).smoothstep(0.38, 1.0).pow(0.7)
hand  = fbm(freq=16, octaves=2, seed=6)
grit  = fine_detail(size=0.010, specks=0.12, pits=0.10, cracks=0, seed=2)         # the grain of the clay, very little of it
high  = body * (0.42 * dome + 0.30 + 0.14 * laying.own + 0.14 * hand - 0.15 * marks.press + 0.014 * prints * marks.lines) + (1 - body) * (0.16 + 0.10 * fbm(freq=30, octaves=3, seed=7))
clay  = mix(mix(mix(sand, warm, laying.pick.smoothstep(0.40, 0.46)), pale, laying.pick.smoothstep(0.62, 0.68)), grey, laying.pick.smoothstep(0.84, 0.90))      # every stone from its own lump of clay
stone = clay * (0.80 + 0.16 * hand + 0.14 * grit.tone) * (0.80 + 0.20 * dome)
material(relief=0.028, tile_size=1.4, base=surface(albedo=mix(earth * (0.7 + 0.6 * grit.tone), stone, body), roughness=mix(0.9, 0.74 - 0.14 * marks.press + 0.08 * grit.tint, body), height=high + 0.008 * grit.height))
