import math
import forge as f

META = {
    "name": "ashveil_hero_showcase",
    "seed": 731,
    "params": {"role": "fighter"},
    "budget": {"tris": 12000, "bones": 24, "materials": 8, "size": {"z": [1.72, 1.92]}},
    "focus": [(0.0, -0.12, 1.58, 0.24), (0.0, -0.1, 0.95, 0.28)],
}

STEEL = "#b9c5ce"
DARK_STEEL = "#8997a2"
GOLD = "#c69b52"
LEATHER = "#49332b"
BONE = "#d4c7a6"
TEAL = "#347f82"
VIOLET = "#7655a8"
SKIN = "#b98268"


def xyz(v):
    return (float(v.x), float(v.y), float(v.z))


def mid(a, b):
    return tuple((x + y) * 0.5 for x, y in zip(xyz(a), xyz(b)))


def build(ctx):
    role = str(ctx.params.role).lower()
    if role not in {"fighter", "mage", "archer"}:
        raise ValueError("role must be fighter, mage or archer")

    m = f.Mesh("ashveil_" + role)
    if role == "fighter":
        h = f.human(m, height=1.82, body="male", build=1.12, skin=SKIN,
                    top="#3e4248", sleeves="long", bottom="#34383d",
                    legs="long", shoes="#292a2d", hair="#49352d",
                    hair_style="short", eyes="#6d9a9c", fingers=True)
        chest = xyz(h.joints["chest"])
        pelvis = xyz(h.joints["pelvis"])
        # Layered breastplate with a raised central ridge and split lower fauld.
        m.sphere(0.235, at=(0, -0.018, chest[2]), scale=(1.0, 0.56, 1.16),
                 subdiv=3, color=STEEL).material("metal")
        m.box((0.29, 0.055, 0.105), at=(0, -0.139, chest[2] + 0.105),
              bevel=0.025, segments=3, color=DARK_STEEL).material("metal")
        m.sphere(0.055, at=(0, -0.177, chest[2] + 0.015),
                 scale=(0.8, 0.38, 1.0), subdiv=2, color=GOLD).material("metal")
        for side in (-1, 1):
            sh = xyz(h.joints["shoulder.L" if side > 0 else "shoulder.R"])
            el = xyz(h.joints["elbow.L" if side > 0 else "elbow.R"])
            wrist = xyz(h.joints["wrist.L" if side > 0 else "wrist.R"])
            m.sphere(0.115, at=(sh[0], sh[1] - 0.015, sh[2]),
                     scale=(1.18, 0.9, 0.82), subdiv=2, color=STEEL).material("metal")
            m.box((0.105, 0.13, 0.20), at=(el[0], el[1] - 0.015, el[2]),
                  bevel=0.025, segments=2, color=DARK_STEEL).material("metal")
            m.box((0.09, 0.115, 0.17), at=(wrist[0], wrist[1] - 0.02, wrist[2]),
                  bevel=0.022, segments=2, color=STEEL).material("metal")
        m.box((0.39, 0.24, 0.085), at=(0, -0.015, pelvis[2] + 0.02),
              bevel=0.035, segments=3, color=LEATHER)
        for side in (-1, 1):
            hip = xyz(h.joints["hip.L" if side > 0 else "hip.R"])
            knee = xyz(h.joints["knee.L" if side > 0 else "knee.R"])
            m.box((0.17, 0.15, 0.25), at=(hip[0], hip[1] - 0.025, (hip[2] + knee[2]) * 0.5),
                  bevel=0.035, segments=2, color=DARK_STEEL).material("metal")
            m.box((0.145, 0.16, 0.13), at=(knee[0], knee[1] - 0.045, knee[2]),
                  bevel=0.03, segments=2, color=STEEL).material("metal")
        hand = xyz(h.joints["hand_end.R"])
        # Distinctive broad-bladed sword, guard, grip and pommel.
        m.blade([(-0.035, 0.12), (0.035, 0.12), (0.027, -0.34),
                 (0.0, -0.48), (-0.027, -0.34)],
                thickness=0.026, edge=0.012, at=(hand[0], hand[1] - 0.035, hand[2] - 0.10),
                color=STEEL, edge_color="#e5edf0").material("polished")
        m.box((0.24, 0.055, 0.045), at=(hand[0], hand[1] - 0.035, hand[2] + 0.045),
              bevel=0.018, segments=3, color=GOLD).material("metal")
        m.cylinder(0.024, 0.19, at=(hand[0], hand[1] - 0.035, hand[2] + 0.19),
                   segments=12, color=LEATHER)
        m.sphere(0.035, at=(hand[0], hand[1] - 0.035, hand[2] + 0.29),
                 subdiv=2, color=GOLD).material("metal")
        shield_hand = xyz(h.joints["hand_end.L"])
        m.sphere(0.19, at=(shield_hand[0], shield_hand[1] - 0.07, shield_hand[2] - 0.015),
                 scale=(0.78, 0.28, 1.12), subdiv=3, color=DARK_STEEL).material("metal")
        m.torus(0.145, 0.012, at=(shield_hand[0], shield_hand[1] - 0.15, shield_hand[2] - 0.015),
                axis="Y", segments=24, sides=6, color=GOLD).material("metal")
        m.sphere(0.06, at=(shield_hand[0], shield_hand[1] - 0.17, shield_hand[2]),
                 scale=(0.8, 0.35, 1.0), subdiv=2, color=GOLD).material("metal")

    elif role == "mage":
        h = f.human(m, height=1.78, body="female", build=0.91, skin="#d3a18a",
                    top="#282c42", sleeves="long", bottom="#272b40",
                    legs="long", shoes="#29283a", hair="#29233a",
                    hair_style="long", eyes="#83c9d1", fingers=True)
        chest = xyz(h.joints["chest"])
        pelvis = xyz(h.joints["pelvis"])
        # Long layered robe, shoulder mantle and luminous arcane trim.
        m.lathe([(0.19, 0.0), (0.23, 0.08), (0.25, 0.34), (0.205, 0.62)],
                at=(0, 0.005, pelvis[2] - 0.04), segments=24,
                colors=["#27263c", "#302b4d", "#39345a", "#29253f"])
        m.sphere(0.225, at=(0, -0.018, chest[2]), scale=(1.0, 0.58, 1.1),
                 subdiv=3, color="#34304e")
        m.torus(0.19, 0.014, at=(0, -0.12, chest[2] + 0.07),
                axis="Y", segments=24, sides=6, color=GOLD).material("metal")
        m.sphere(0.045, at=(0, -0.157, chest[2] + 0.02),
                 scale=(0.7, 0.4, 1.15), subdiv=2, color=VIOLET).material("glow", glow="#9568e8", strength=2.2)
        for side in (-1, 1):
            sh = xyz(h.joints["shoulder.L" if side > 0 else "shoulder.R"])
            wrist = xyz(h.joints["wrist.L" if side > 0 else "wrist.R"])
            m.sphere(0.105, at=(sh[0], sh[1] - 0.012, sh[2]),
                     scale=(1.15, 0.9, 0.75), subdiv=2, color="#4c426d")
            m.torus(0.052, 0.009, at=(wrist[0], wrist[1] - 0.025, wrist[2]),
                    axis="Z", segments=16, sides=5, color=GOLD).material("metal")
        # Hooded crown and layered shoulder mantle.
        head = xyz(h.joints["head_core"])
        m.sphere(0.145, at=(0, 0.018, head[2] + 0.045),
                 scale=(1.12, 1.0, 1.22), subdiv=3, color="#302a48")
        m.sphere(0.035, at=(0, -0.135, head[2] + 0.01),
                 scale=(0.7, 0.4, 1.0), subdiv=2, color="#79d6d3").material("glow", glow="#58d8d1", strength=1.7)
        hand = xyz(h.joints["hand_end.R"])
        staff_x = hand[0] - 0.015
        m.cylinder(0.021, 1.48, at=(staff_x, hand[1] - 0.035, 0.78),
                   segments=12, color="#59402f")
        m.torus(0.035, 0.009, at=(staff_x, hand[1] - 0.035, 1.48),
                segments=16, sides=6, color=GOLD).material("metal")
        m.sphere(0.085, at=(staff_x, hand[1] - 0.035, 1.58),
                 scale=(0.78, 0.72, 1.18), subdiv=3, color=VIOLET).material("glow", glow="#9c65f0", strength=2.8)
        for a in range(3):
            ang = a * 2.094
            m.sphere(0.018, at=(staff_x + math.cos(ang) * 0.07,
                                hand[1] - 0.035 + math.sin(ang) * 0.07, 1.58),
                     subdiv=2, color="#c6a5ff").material("glow", glow="#b98cff", strength=2.0)

    else:
        h = f.human(m, height=1.76, body="female", build=0.94, skin="#c58f75",
                    top="#514037", sleeves="short", bottom="#39443c",
                    legs="long", shoes="#302c28", hair="#5b3527",
                    hair_style="long", eyes="#8cba88", fingers=True)
        chest = xyz(h.joints["chest"])
        pelvis = xyz(h.joints["pelvis"])
        # Layered leather brigandine, asymmetric shoulder guard and fitted bracers.
        m.sphere(0.215, at=(0, -0.015, chest[2]), scale=(1.0, 0.55, 1.05),
                 subdiv=3, color="#594337")
        m.box((0.31, 0.045, 0.055), at=(0, -0.14, chest[2] + 0.09),
              bevel=0.018, segments=2, color=GOLD).material("metal")
        m.box((0.36, 0.16, 0.065), at=(0, -0.012, pelvis[2] + 0.03),
              bevel=0.025, segments=3, color=LEATHER)
        for side in (-1, 1):
            sh = xyz(h.joints["shoulder.L" if side > 0 else "shoulder.R"])
            el = xyz(h.joints["elbow.L" if side > 0 else "elbow.R"])
            wrist = xyz(h.joints["wrist.L" if side > 0 else "wrist.R"])
            m.sphere(0.102 if side > 0 else 0.078, at=(sh[0], sh[1] - 0.02, sh[2]),
                     scale=(1.0, 0.75, 0.8), subdiv=2,
                     color="#8b6949" if side > 0 else "#594337")
            m.box((0.095, 0.105, 0.15), at=(el[0], el[1] - 0.025, el[2]),
                  bevel=0.022, segments=2, color="#72543b")
            m.torus(0.055, 0.012, at=(wrist[0], wrist[1] - 0.02, wrist[2]),
                    axis="Z", segments=16, sides=5, color=GOLD).material("metal")
        # Hood, scarf, belt pouches and back quiver.
        head = xyz(h.joints["head_core"])
        m.sphere(0.135, at=(0, 0.018, head[2] + 0.045),
                 scale=(1.08, 1.0, 1.12), subdiv=3, color="#4a332a")
        m.box((0.26, 0.12, 0.07), at=(0, -0.11, chest[2] + 0.20),
              bevel=0.025, segments=2, color="#78604a")
        m.box((0.13, 0.09, 0.10), at=(0.18, -0.07, pelvis[2] + 0.01),
              bevel=0.018, segments=2, color="#604331")
        m.cylinder(0.065, 0.52, at=(0, 0.16, pelvis[2] + 0.28),
                   segments=12, color="#624b37")
        # Curved laminated bow and taut string held beside the left hand.
        hand = xyz(h.joints["hand_end.L"])
        bx = hand[0] + 0.08
        bz = hand[2] + 0.04
        path = [(bx, hand[1] - 0.06, bz - 0.42),
                (bx + 0.10, hand[1] - 0.06, bz - 0.27),
                (bx + 0.14, hand[1] - 0.06, bz),
                (bx + 0.10, hand[1] - 0.06, bz + 0.27),
                (bx, hand[1] - 0.06, bz + 0.42)]
        bow = m.sweep(path, [(-0.014, -0.009), (0.014, -0.009),
                             (0.014, 0.009), (-0.014, 0.009)], color="#a47a4e")
        bow.material("matte")
        m.sweep([(bx, hand[1] - 0.045, bz - 0.42),
                 (bx + 0.02, hand[1] - 0.045, bz),
                 (bx, hand[1] - 0.045, bz + 0.42)],
                [(-0.002, -0.002), (0.002, -0.002),
                 (0.002, 0.002), (-0.002, 0.002)], color="#d7c6a0")
        for n in range(3):
            m.cylinder(0.006, 0.56, at=(0.015 + n * 0.018, 0.16, pelvis[2] + 0.53),
                       segments=6, color=BONE)

    # Shared restrained detailing: readable from the actual mobile game camera.
    for side in (-1, 1):
        m.sphere(0.018, at=(side * 0.055, -0.205, 1.54),
                 subdiv=2, color=GOLD).material("metal")
    m.weather(ctx.rng, edge_wear=0.025, cavity=0.18, ground_ao=0.12, face_jitter=0.008)
    return h.rig(m.done(smooth_angle=52))
