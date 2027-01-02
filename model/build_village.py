#!/usr/bin/env python3
"""Xmas Village — parametric 3D model builder.

Builds the full village to the dimensions in docs/DESIGN.md (millimetres,
base board 1200 x 800 mm, figures ~1:24 scale) and exports:
  model/xmas_village.glb   full scene, named nodes for every moving part
  model/xmas_village.obj   flattened world-space mesh
  model/preview.png        rendered isometric preview (night mood)

Moving parts are separate named nodes, built in local coordinates so they can
be re-posed in Blender: Carousel_Rotor, Star_Riser, Angel_Rotor, Cradle,
Drawbridge, Toucan_Beak, Shepherd.

Requires: numpy, scipy, trimesh, matplotlib.
"""

from pathlib import Path

import numpy as np
import trimesh
from trimesh.creation import box, cone, cylinder, icosphere

OUT = Path(__file__).resolve().parent

# palette (RGBA)
WOOD = (146, 104, 66, 255)
GRASS = (104, 150, 90, 255)
SAND = (226, 205, 150, 255)
STONE = (168, 162, 152, 255)
WATER = (70, 130, 200, 255)
CREAM = (245, 232, 200, 255)
SLATE = (70, 80, 105, 255)
RED = (178, 45, 45, 255)
GREEN = (46, 110, 60, 255)
DARK_GREEN = (30, 90, 50, 255)
GOLD = (255, 200, 60, 255)
GLOW = (255, 224, 150, 255)  # emissive-looking windows
BROWN = (110, 75, 45, 255)
BLUE = (60, 90, 190, 255)
WHITE = (240, 240, 235, 255)
GRAY = (150, 150, 155, 255)
BLACK = (35, 35, 40, 255)
ORANGE = (240, 130, 40, 255)
PINK = (230, 120, 150, 255)
YELLOW = (250, 220, 90, 255)
BRONZE = (120, 90, 60, 255)
ROCK = (120, 115, 110, 255)

scene = trimesh.Scene()


def base_center(mesh):
    """Re-center a primitive: x/y centered, z base at 0."""
    b = mesh.bounds
    mesh.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    return mesh


def paint(mesh, color):
    mesh.visual.face_colors = color
    return mesh


def emit(name, parts, x=0, y=0, z=20, rz=0):
    """parts = [(mesh, color), ...] in local coords -> one named scene node."""
    meshes = [paint(m, c) for m, c in parts]
    world = trimesh.util.concatenate(meshes)
    transform = trimesh.transformations.translation_matrix([x, y, z])
    if rz:
        transform = transform @ trimesh.transformations.rotation_matrix(
            np.deg2rad(rz), [0, 0, 1]
        )
    scene.add_geometry(world, node_name=name, geom_name=name, transform=transform)


def B(w, d, h, z=0, x=0, y=0):
    m = base_center(box([w, d, h]))
    m.apply_translation([x, y, z])
    return m


def C(r, h, z=0, x=0, y=0, sections=20):
    m = base_center(cylinder(r, h, sections=sections))
    m.apply_translation([x, y, z])
    return m


def cone_at(r, h, z=0, x=0, y=0, sections=20):
    m = base_center(cone(r, h, sections=sections))
    m.apply_translation([x, y, z])
    return m


def SPH(r, z=0, x=0, y=0, scale_z=1.0, subdiv=2):
    m = icosphere(subdivisions=subdiv, radius=r)
    if scale_z != 1.0:
        m.apply_scale([1, 1, scale_z])
    b = m.bounds
    m.apply_translation([x - (b[0][0] + b[1][0]) / 2, y - (b[0][1] + b[1][1]) / 2, z - b[0][2]])
    return m


def roof_prism(w, d, h):
    """Gabled roof: ridge along y, base centered at z=0."""
    x, y = w / 2, d / 2
    verts = [
        [-x, -y, 0], [x, -y, 0], [x, y, 0], [-x, y, 0],
        [0, -y, h], [0, y, h],
    ]
    faces = [
        [0, 1, 4], [2, 3, 5], [1, 2, 5], [1, 5, 4],
        [3, 0, 4], [3, 4, 5], [0, 3, 2], [0, 2, 1],
    ]
    m = trimesh.Trimesh(vertices=verts, faces=faces)
    m.fix_normals()
    return m


def star_mesh(r_out, r_in, thickness, points=5):
    n = points * 2
    ring = []
    for i in range(n):
        ang = np.pi / 2 + i * np.pi / points
        r = r_out if i % 2 == 0 else r_in
        ring.append([r * np.cos(ang), r * np.sin(ang)])
    verts = [[x, y, -thickness / 2] for x, y in ring]
    verts += [[x, y, thickness / 2] for x, y in ring]
    verts += [[0, 0, -thickness / 2], [0, 0, thickness / 2]]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, 2 * n], [n + j, n + i, 2 * n + 1],
                  [i, n + i, n + j], [i, n + j, j]]
    m = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    m.fix_normals()
    return m


def figure(robe, h=75, skin=(230, 190, 150, 255), hat=None):
    """Simple robed figurine, base at z=0, total height h."""
    parts = [
        (C(h * 0.17, h * 0.55), robe),
        (SPH(h * 0.115, z=h * 0.55 + h * 0.20), skin),
    ]
    if hat:
        parts.append((cone_at(h * 0.13, h * 0.18, z=h * 0.80), hat))
    return parts


def quadruped(body, h=40):
    """Ox/donkey: body, 4 legs, head, ears. Base at z=0, facing +x."""
    parts = [(B(h * 1.2, h * 0.55, h * 0.5, z=h * 0.5), body)]
    for dx in (-0.4, 0.4):
        for dy in (-0.18, 0.18):
            parts.append((C(h * 0.07, h * 0.5, x=dx * h, y=dy * h, sections=8), body))
    parts.append((B(h * 0.45, h * 0.4, h * 0.45, z=h * 0.75, x=h * 0.65), body))
    parts.append((cone_at(h * 0.08, h * 0.25, z=h * 1.15, x=h * 0.55, y=h * 0.12, sections=8), body))
    parts.append((cone_at(h * 0.08, h * 0.25, z=h * 1.15, x=h * 0.55, y=-h * 0.12, sections=8), body))
    return parts


# ---------------------------------------------------------------- base & zones
emit("Base_Board", [(B(1200, 800, 20), WOOD)], x=600, y=400, z=0)
emit("Zone_French", [(B(320, 640, 2), GRASS)], x=200, y=400, z=20)
emit("Zone_Square", [(B(400, 680, 2), STONE)], x=600, y=400, z=20)
emit("Zone_Brazil", [(B(320, 640, 2), SAND)], x=1000, y=400, z=20)
emit("Stream", [(B(1200, 60, 3), WATER)], x=600, y=40, z=20)


# ---------------------------------------------------------------- French quarter
def chalet(name, wall, roof, x, y, rz=0, w=140, d=110, wall_h=90, roof_h=70):
    parts = [
        (B(w, d, wall_h), wall),
        (roof_prism(w + 16, d + 16, roof_h).apply_translation([0, 0, wall_h]), roof),
        (B(24, 4, 34, z=0, y=-d / 2 - 1), BROWN),                       # door
        (B(26, 4, 26, z=40, x=-w / 4, y=-d / 2 - 1), GLOW),             # windows
        (B(26, 4, 26, z=40, x=w / 4, y=-d / 2 - 1), GLOW),
        (B(26, 4, 26, z=40, x=-w / 4, y=d / 2 + 1), GLOW),
        (B(26, 4, 26, z=40, x=w / 4, y=d / 2 + 1), GLOW),
        (B(18, 18, 45, z=wall_h + 20, x=w / 4, y=d / 4), SLATE),        # chimney
        (B(w + 20, 10, 8, z=30, y=-d / 2 - 6), GREEN),                  # flower box
    ]
    emit(name, parts, x=x, y=y, rz=rz)


chalet("Chalet_A", CREAM, SLATE, x=120, y=540, rz=12)
chalet("Chalet_B", (235, 210, 180, 255), RED, x=285, y=610, rz=-8, w=120, d=100)
chalet("Chalet_C", (220, 225, 235, 255), SLATE, x=130, y=300, rz=5, w=120, d=100, wall_h=80)

# Maison du Papanoël — red cottage, green shutters
parts = [
    (B(130, 110, 85), RED),
    (roof_prism(146, 126, 60).apply_translation([0, 0, 85]), GREEN),
    (B(24, 4, 34, y=-56), BROWN),
    (B(24, 4, 24, z=40, x=-35, y=-56), GLOW),
    (B(24, 4, 24, z=40, x=35, y=-56), GLOW),
    (B(8, 4, 24, z=40, x=-35, y=-58), GREEN),
    (B(8, 4, 24, z=40, x=35, y=-58), GREEN),
]
emit("Papanoel_Cottage", parts, x=150, y=700)

# Tour Eiffel — 600 mm decorative open-lattice tower
parts = []
levels = 8
for i in range(levels):
    z0 = i * 62
    wm = 150 * (1 - (i + 0.5) / (levels + 1.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append((B(12, 12, 62, z=z0, x=sx * wm / 2, y=sy * wm / 2), BRONZE))
    # horizontal braces on the 4 faces
    parts.append((B(wm, 6, 6, z=z0 + 28, y=wm / 2), BRONZE))
    parts.append((B(wm, 6, 6, z=z0 + 28, y=-wm / 2), BRONZE))
    parts.append((B(6, wm, 6, z=z0 + 28, x=wm / 2), BRONZE))
    parts.append((B(6, wm, 6, z=z0 + 28, x=-wm / 2), BRONZE))
parts.append((B(130, 130, 10, z=186), BRONZE))   # 1st platform
parts.append((B(70, 70, 10, z=434), BRONZE))     # 2nd platform
parts.append((C(6, 90, z=496), BRONZE))          # antenna
for k in range(6):                               # sparkling lights on the posts
    z = 30 + k * 90
    wm = 150 * (1 - (z / 62) / (levels + 1.5))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append((SPH(5, z=z, x=sx * wm / 2, y=sy * wm / 2, subdiv=1), GLOW))
emit("Eiffel_Tower", parts, x=280, y=420)

# Vin Chaud stand — striped canopy + copper pot
parts = [
    (B(90, 50, 45), BROWN),
    (B(96, 56, 6, z=45), CREAM),
]
for k in range(6):
    parts.append((B(16, 60, 4, z=95, x=-40 + k * 16), RED if k % 2 == 0 else CREAM))
for sx in (-1, 1):
    for sy in (-1, 1):
        parts.append((C(3, 55, x=sx * 42, y=sy * 24, sections=8), BROWN))
parts.append((C(14, 20, z=51, x=-20), (190, 110, 60, 255)))
parts.append((C(6, 8, z=51, x=15, y=10, sections=10), CREAM))
parts.append((C(6, 8, z=51, x=15, y=-10, sections=10), CREAM))
emit("Vin_Chaud_Stand", parts, x=150, y=120)


# ---------------------------------------------------------------- crèche / grotto
emit("Grotto_Rock", [(SPH(110, scale_z=0.25, subdiv=1), ROCK)], x=600, y=500, z=20)
emit("Grotto_Terrace", [(C(95, 40), STONE)], x=600, y=500, z=40)  # top at z=80
# open-front stable so the figures stay visible
stable = [
    (B(130, 6, 70, y=47), BROWN),          # back wall
    (B(6, 100, 70, x=-62), BROWN),         # side walls
    (B(6, 100, 70, x=62), BROWN),
    (roof_prism(150, 116, 45).apply_translation([0, 0, 70]), SLATE),
]
emit("Stable", stable, x=600, y=520, z=80)
emit("Mary", figure(BLUE), x=555, y=490, z=80)
emit("Joseph", figure(BROWN, hat=BROWN), x=645, y=490, z=80)
emit("Manger", [(B(36, 22, 10), BROWN)], x=600, y=480, z=80)
emit("Baby_Jesus", [(B(24, 12, 8, z=10), GLOW)], x=600, y=480, z=80)
emit("Ox", quadruped((190, 160, 140, 255)), x=520, y=545, z=80, rz=90)
emit("Donkey", quadruped(GRAY, h=36), x=680, y=545, z=80, rz=-90)
for k, (robe, dx) in enumerate([(GREEN, -70), (PINK, 0), (GOLD, 70)]):
    emit(f"King_{k + 1}", figure(robe, h=70, hat=GOLD), x=600 + dx, y=455, z=80)

santon_robes = [(128, 90, 60, 255), (90, 120, 170, 255), (150, 90, 120, 255), (90, 140, 90, 255)]
for k, robe in enumerate(santon_robes):
    ang = np.deg2rad(200 + k * 40)
    emit(f"Santon_{k + 1}", figure(robe, h=45, hat=BROWN),
         x=600 + 150 * np.cos(ang), y=500 + 150 * np.sin(ang), z=22)

# moving: star riser (rod + star, local origin at its base)
emit("Star_Riser", [
    (C(3, 120, sections=8), BRONZE),
    (star_mesh(22, 9, 6).apply_translation([0, 0, 135]), GOLD),
], x=600, y=575, z=80)
# moving: angel rotor + its pole
emit("Angel_Pole", [(C(2, 80, sections=8), BRONZE)], x=600, y=430, z=80)
angel = figure(WHITE, h=60, hat=GOLD) + [
    (B(30, 4, 22, z=35, x=-22, y=6), WHITE),
    (B(30, 4, 22, z=35, x=22, y=6), WHITE),
]
emit("Angel_Rotor", angel, x=600, y=430, z=160)
# moving: cradle
runner_l = cylinder(4, 52, sections=8)
runner_l.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
runner_l.apply_translation([0, -16, 4])
runner_r = cylinder(4, 52, sections=8)
runner_r.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
runner_r.apply_translation([0, 16, 4])
cradle = [
    (B(50, 30, 18, z=8), BROWN),
    (B(50, 4, 14, z=18, y=-13), BROWN),
    (B(50, 4, 14, z=18, y=13), BROWN),
    (B(40, 20, 6, z=18), GLOW),
    (runner_l, BROWN),
    (runner_r, BROWN),
]
emit("Cradle", cradle, x=510, y=500, z=80)
# moving: shepherd with staff
emit("Shepherd", figure((150, 120, 80, 255), h=70, hat=BROWN) + [
    (C(2, 80, x=12, sections=8), BROWN),
], x=670, y=500, z=80)


# ---------------------------------------------------------------- central square
def christmas_tree(x, y):
    parts = [(C(8, 30), BROWN)]
    for k, (r, h, z) in enumerate([(70, 90, 25), (55, 80, 85), (38, 70, 140)]):
        parts.append((cone_at(r, h, z=z), DARK_GREEN if k % 2 else GREEN))
    parts.append((star_mesh(16, 7, 5).apply_translation([0, 0, 225]), GOLD))
    for k in range(14):  # baubles
        ang = k * 2.4
        r = 55 - (k % 3) * 12
        parts.append((SPH(4, z=45 + (k % 5) * 32, x=r * np.cos(ang), y=r * np.sin(ang), subdiv=1),
                      [RED, GOLD, BLUE, WHITE][k % 4]))
    emit("Christmas_Tree", parts, x=x, y=y)


christmas_tree(450, 220)

# carousel — moving rotor built in local coords
rotor = [
    (C(65, 8, z=22), CREAM),
    (C(6, 90, z=30), GOLD),
    (cone_at(78, 45, z=112), RED),
    (SPH(7, z=157), GOLD),
]
for k in range(4):
    ang = k * np.pi / 2
    hx, hy = 42 * np.cos(ang), 42 * np.sin(ang)
    rotor.append((C(2.5, 82, z=30, x=hx, y=hy, sections=8), GOLD))
    horse = [
        (B(30, 12, 14, z=45), WHITE),
        (B(10, 10, 16, z=55, x=13), WHITE),
        (B(4, 4, 14, z=31, x=-10, y=-4), WHITE),
        (B(4, 4, 14, z=31, x=10, y=-4), WHITE),
        (B(4, 4, 14, z=31, x=-10, y=4), WHITE),
        (B(4, 4, 14, z=31, x=10, y=4), WHITE),
    ]
    for m, c in horse:
        m.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
        rotor.append((m, c))
emit("Carousel_Base", [(C(72, 22), STONE)], x=740, y=220)
emit("Carousel_Rotor", rotor, x=740, y=220, z=20)

emit("Fountain", [
    (C(42, 16), STONE),
    (C(36, 4, z=12), WATER),
    (C(8, 40), STONE),
    (C(20, 6, z=40), STONE),
    (C(16, 3, z=46), WATER),
], x=600, y=320)

# drawbridge over the stream — hinge at local y=-30
bridge = [
    (B(90, 60, 6), WOOD),
    (B(90, 4, 12, z=6, y=-28), BROWN),
    (B(90, 4, 12, z=6, y=28), BROWN),
]
emit("Drawbridge", bridge, x=600, y=40, z=26)
emit("Bridge_Piers", [(B(10, 70, 26, x=-50), STONE), (B(10, 70, 26, x=50), STONE)],
     x=600, y=40, z=20)

# lampposts and benches around the square
for k, (lx, ly) in enumerate([(420, 120), (780, 120), (420, 700), (780, 700)]):
    emit(f"Lamppost_{k + 1}", [
        (C(4, 90, sections=10), BLACK),
        (SPH(9, z=90), GLOW),
        (cone_at(12, 10, z=99, sections=10), BLACK),
    ], x=lx, y=ly, z=22)
for k, (bx, by) in enumerate([(520, 140), (690, 140)]):
    emit(f"Bench_{k + 1}", [
        (B(50, 16, 4, z=12), WOOD),
        (B(50, 4, 14, z=16, y=6), WOOD),
        (B(4, 12, 12, x=-20), BLACK),
        (B(4, 12, 12, x=20), BLACK),
    ], x=bx, y=by, z=22)


# ---------------------------------------------------------------- Brazilian quarter
emit("Cristo_Hill", [(cone_at(135, 95, sections=28), GRASS)], x=1000, y=520, z=20)
cristo = [
    (B(26, 26, 12), STONE),
    (C(11, 70, z=12), WHITE),                       # robe
    (SPH(9, z=82), (230, 190, 150, 255)),
    (B(86, 10, 10, z=58), WHITE),                   # arms
]
emit("Cristo_Redentor", cristo, x=1000, y=520, z=115)
for sx in (-1, 1):
    emit(f"Cristo_Floodlight_{sx}", [(B(14, 10, 8), GLOW)], x=1000 + sx * 60, y=370, z=22)

# casa tropical — bright tiles, flat roof, hammock
house = [
    (B(150, 120, 90), (240, 200, 90, 255)),
    (B(154, 124, 8, z=90), (60, 160, 170, 255)),
    (B(30, 4, 45, y=-61), BROWN),
    (B(30, 4, 26, z=45, x=-45, y=-61), GLOW),
    (B(30, 4, 26, z=45, x=45, y=-61), GLOW),
]
for k, c in enumerate([PINK, (60, 160, 170, 255), GREEN]):
    house.append((B(30, 4, 60, z=15, x=-60 + k * 60, y=61), c))
emit("Casa_Tropical", house, x=1000, y=250)

# palms
for k, (px, py) in enumerate([(880, 180), (1120, 180), (1120, 380)]):
    palm = [(C(7, 110, sections=10), BROWN)]
    for j in range(7):
        ang = j * np.pi * 2 / 7
        leaf = base_center(box([70, 18, 4]))
        leaf.apply_transform(trimesh.transformations.rotation_matrix(0.45, [0, 1, 0]))
        leaf.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
        leaf.apply_translation([35 * np.cos(ang), 35 * np.sin(ang), 108])
        palm.append((leaf, GREEN))
    palm.append((SPH(8, z=108), (150, 110, 60, 255)))
    emit(f"Palm_{k + 1}", palm, x=px, y=py, z=20)

# toucan on a perch — beak is a separate moving node
toucan = [
    (C(4, 60, sections=8), BROWN),
    (C(30, 4, z=58), BROWN),
    (SPH(16, z=62, scale_z=1.25), BLACK),
    (SPH(10, z=92, x=6), WHITE),
    (B(6, 4, 30, z=40, x=-14), BLACK),
]
emit("Toucan_Body", toucan, x=900, y=300, z=20)
emit("Toucan_Beak", [(cone_at(7, 26, sections=12).apply_transform(
    trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])), ORANGE),
    (SPH(4, z=0, x=22), RED)], x=916, y=300, z=114)

# samba stage
stage = [(B(170, 80, 20), BROWN), (B(170, 6, 40, z=20, y=37), RED)]
emit("Samba_Stage", stage, x=1000, y=690, z=20)
emit("Musician_1", figure(GREEN, h=60), x=950, y=690, z=40)
emit("Musician_2", figure(YELLOW, h=60, hat=GREEN), x=1050, y=690, z=40)
emit("Surdo", [(C(18, 40), RED), (C(19, 4, z=36), CREAM)], x=950, y=670, z=40)

# Casa do Papai Noel — beach edition
emit("Casa_Papai_Noel", [
    (B(110, 90, 70), (90, 170, 220, 255)),
    (roof_prism(124, 104, 45).apply_translation([0, 0, 70]), ORANGE),
    (B(22, 4, 30, y=-46), BROWN),
    (B(22, 4, 20, z=35, x=30, y=-46), GLOW),
    (SPH(10, z=85, x=-30), (230, 190, 150, 255)),  # Papai Noel head
    (cone_at(12, 14, z=92, x=-30), WHITE),
    (B(26, 6, 5, z=84, x=-30, y=-8), BLACK),       # sunglasses
], x=870, y=600)

# bandeirinhas — flag bunting between two poles
bunting = [(C(3, 120, x=-90, sections=8), BROWN), (C(3, 120, x=90, sections=8), BROWN)]
for k in range(9):
    fx = -80 + k * 20
    flag = trimesh.Trimesh(
        vertices=[[-6, 0, 0], [6, 0, 0], [0, 0, -18]], faces=[[0, 1, 2]]
    )
    flag.apply_translation([fx, 0, 112 - abs(fx) * 0.08])
    bunting.append((flag, [GREEN, YELLOW, BLUE][k % 3]))
emit("Bandeirinhas", bunting, x=1000, y=400, z=20)


# ---------------------------------------------------------------- export & preview
def export() -> trimesh.Trimesh:
    glb = OUT / "xmas_village.glb"
    scene.export(file_obj=str(glb))
    world = scene.to_mesh()
    world.export(file_obj=str(OUT / "xmas_village.obj"))
    print(f"  {glb.name}  ({len(scene.geometry)} nodes)")
    print(f"  xmas_village.obj  ({len(world.faces)} triangles)")
    return world


def preview(world) -> None:
    """Orthographic z-buffer software render (no OpenGL needed), night mood."""
    import matplotlib.image as mpimg

    W, H = 1600, 1000
    azim, elev = np.deg2rad(-58), np.deg2rad(26)
    toward = np.array([np.cos(elev) * np.cos(azim),
                       np.cos(elev) * np.sin(azim), np.sin(elev)])
    right = np.cross([0, 0, 1], toward)
    right /= np.linalg.norm(right)
    up = np.cross(toward, right)

    verts = world.vertices
    u, v, depth = verts @ right, verts @ up, verts @ toward
    scale = min(W * 0.92 / (u.max() - u.min()), H * 0.88 / (v.max() - v.min()))
    px = (u - u.mean()) * scale + W / 2
    py = H / 2 - (v - v.mean()) * scale
    pts = np.stack([px, py, depth], axis=1)
    tris = pts[world.faces]

    light = np.array([0.35, -0.45, 0.82])
    light /= np.linalg.norm(light)
    intensity = 0.45 + 0.55 * np.clip(world.face_normals @ light, 0, 1)
    base = world.visual.face_colors[:, :3] / 255.0
    colors = np.clip(base * intensity[:, None] + 0.04, 0, 1)

    img = np.zeros((H, W, 3))
    img[:] = (13 / 255, 19 / 255, 38 / 255)
    zbuf = np.full((H, W), -np.inf)

    for i in range(len(tris)):
        t = tris[i]
        x_min = max(int(np.floor(t[:, 0].min())), 0)
        x_max = min(int(np.ceil(t[:, 0].max())) + 1, W)
        y_min = max(int(np.floor(t[:, 1].min())), 0)
        y_max = min(int(np.ceil(t[:, 1].max())) + 1, H)
        if x_min >= x_max or y_min >= y_max:
            continue
        denom = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + \
            (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
        if abs(denom) < 1e-9:
            continue
        xs, ys = np.meshgrid(np.arange(x_min, x_max) + 0.5,
                             np.arange(y_min, y_max) + 0.5)
        w0 = ((t[1, 1] - t[2, 1]) * (xs - t[2, 0]) +
              (t[2, 0] - t[1, 0]) * (ys - t[2, 1])) / denom
        w1 = ((t[2, 1] - t[0, 1]) * (xs - t[2, 0]) +
              (t[0, 0] - t[2, 0]) * (ys - t[2, 1])) / denom
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any():
            continue
        z = w0 * t[0, 2] + w1 * t[1, 2] + w2 * t[2, 2]
        sub_z = zbuf[y_min:y_max, x_min:x_max]
        update = inside & (z > sub_z)
        sub_z[update] = z[update]
        sub_img = img[y_min:y_max, x_min:x_max]
        sub_img[update] = colors[i]

    mpimg.imsave(OUT / "preview.png", img)
    print("  preview.png")


if __name__ == "__main__":
    world = export()
    preview(world)
