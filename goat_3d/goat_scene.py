"""
Mountain goat balancing on a narrow cliff ledge (low-poly 3D, Blender Cycles).

Run headless (Blender 4.2 LTS recommended):

    blender -b -P goat_scene.py -- --start 1 --end 960 --out frames --samples 64

Options (after the "--"):
    --start N     first frame to render        (default 1)
    --end N       last frame to render         (default 792 = 33 s at 24 fps)
    --out DIR     folder for PNG frames        (default frames)
    --samples N   Cycles render samples        (default 64)

Scene is built procedurally, so nothing needs to be downloaded.
"""

import math
import os
import sys
import random

import bpy
import bmesh
from mathutils import Vector, noise


# ---------------------------------------------------------------- settings ---
FPS = 24
DURATION_SEC = 33
WIDTH, HEIGHT = 1280, 720
LEDGE_Z = 2.9                 # height of the ledge top (world units)
PIVOT = Vector((0.0, -4.5, LEDGE_Z))   # feet contact point = goat pivot
random.seed(7)


def cli_arg(name, default):
    argv = sys.argv
    if "--" not in argv:
        return default
    argv = argv[argv.index("--") + 1:]
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


START = int(cli_arg("--start", 1))
END = int(cli_arg("--end", FPS * DURATION_SEC))
OUT = cli_arg("--out", "frames")
SAMPLES = int(cli_arg("--samples", 64))


# ------------------------------------------------------------- scene setup ---
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def configure_gpu():
    """Use a GPU if Cycles can find one, otherwise fall back to CPU."""
    scene.render.engine = "CYCLES"
    has_gpu = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dtype in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = dtype
                break
            except TypeError:
                continue
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = dev.type != "CPU"
            has_gpu = has_gpu or dev.use
    except Exception as exc:  # no GPU support in this Blender build
        print("GPU setup skipped:", exc)
    scene.cycles.device = "GPU" if has_gpu else "CPU"
    print("Cycles device:", scene.cycles.device)


configure_gpu()
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except TypeError:
    pass

scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    scene.view_settings.view_transform = "Filmic"

scene.frame_end = END
scene.frame_start = START


# ---------------------------------------------------------------- helpers ---
def make_material(name, color, rough=0.85, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    return m


def make_rock_material(name, base, variation=0.25):
    """Rock colour with a noise-driven colour ramp for natural variation."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.92

    coords = nodes.new("ShaderNodeTexCoord")
    noise_node = nodes.new("ShaderNodeTexNoise")
    noise_node.inputs["Scale"].default_value = 5.0
    noise_node.inputs["Detail"].default_value = 8.0
    ramp = nodes.new("ShaderNodeValToRGB")
    dark = tuple(max(0.0, c * (1 - variation)) for c in base) + (1.0,)
    light = tuple(min(1.0, c * (1 + variation)) for c in base) + (1.0,)
    ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].color = light

    links.new(coords.outputs["Object"], noise_node.inputs["Vector"])
    links.new(noise_node.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def link_to_scene(obj):
    scene.collection.objects.link(obj)
    return obj


def set_parent(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


def add_ellipsoid(name, local, scale, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=18, ring_count=10, location=PIVOT + Vector(local))
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    if parent:
        set_parent(o, parent)
    return o


def add_cone(name, local, r1, r2, depth, rot, mat, parent=None):
    bpy.ops.mesh.primitive_cone_add(
        vertices=10, radius1=r1, radius2=r2, depth=depth,
        location=PIVOT + Vector(local))
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = rot
    o.data.materials.append(mat)
    if parent:
        set_parent(o, parent)
    return o


def add_box(name, local, scale, mat, rot=(0, 0, 0), parent=None, world=False):
    bpy.ops.mesh.primitive_cube_add(
        size=1.0, location=(Vector(local) if world else PIVOT + Vector(local)))
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    o.data.materials.append(mat)
    if parent:
        set_parent(o, parent)
    return o


def add_cylinder(name, local, radius, depth, mat, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=10, radius=radius, depth=depth,
        location=PIVOT + Vector(local))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    if parent:
        set_parent(o, parent)
    return o


# ----------------------------------------------------------------- materials -
M_FUR = make_material("GoatFur", (0.90, 0.88, 0.82), rough=0.9)
M_DARK = make_material("GoatDark", (0.06, 0.05, 0.05), rough=0.6)
M_HOOF = make_material("Hoof", (0.10, 0.09, 0.08), rough=0.5)
M_EYE = make_material("Eye", (0.02, 0.02, 0.02), rough=0.2)
M_ROCK_WALL = make_rock_material("RockWall", (0.36, 0.33, 0.30), 0.30)
M_ROCK_LEDGE = make_rock_material("RockLedge", (0.30, 0.27, 0.25), 0.25)


# ------------------------------------------------------------------ cliff ----
def build_cliff_wall():
    """A large cliff face built from a grid, with noise-based relief."""
    half_w, half_h = 14.0, 10.0
    segs_x, segs_z = 160, 120
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=segs_x, y_segments=segs_z, size=1.0)
    # Normalise whatever size create_grid produced to -1..1 on both axes.
    xs = [v.co.x for v in bm.verts]
    zs = [v.co.y for v in bm.verts]
    cx, cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
    sx, sz = (max(xs) - min(xs)) / 2, (max(zs) - min(zs)) / 2
    for v in bm.verts:
        x = (v.co.x - cx) / sx * half_w   # -half_w .. +half_w
        z = (v.co.y - cz) / sz * half_h   # -half_h .. +half_h
        # Layered rock: fractal relief plus horizontal strata.
        relief = 0.0
        amp, freq = 0.7, 0.35
        for _ in range(4):
            relief += amp * noise.noise(Vector((x * freq, z * freq, 0.5)))
            amp *= 0.5
            freq *= 2.1
        strata = 0.12 * math.sin(z * 2.2 + 0.6 * noise.noise(Vector((x * 0.2, z * 0.2, 1.0))))
        y = -4.0 - relief * 0.6 - strata
        v.co = Vector((x, y, z))
    bm.normal_update()
    mesh = bpy.data.meshes.new("CliffWallMesh")
    bm.to_mesh(mesh)
    bm.free()
    wall = bpy.data.objects.new("CliffWall", mesh)
    link_to_scene(wall)
    wall.data.materials.append(M_ROCK_WALL)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return wall


build_cliff_wall()

# Narrow ledge the goat stands on (its top sits at LEDGE_Z).
ledge = add_box("Ledge", (0.0, 0.0, 0.0), (0.95, 0.62, 0.30), M_ROCK_LEDGE,
                world=True)
ledge.location = Vector((0.0, -4.55, LEDGE_Z - 0.30))  # top surface = LEDGE_Z
bev = ledge.modifiers.new("Bevel", "BEVEL")
bev.width = 0.05
bev.segments = 2

# Small loose pebbles on the ledge edge for detail.
for i in range(6):
    px = random.uniform(-0.8, 0.8)
    py = random.uniform(-5.1, -4.8)
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=8, ring_count=5, radius=random.uniform(0.03, 0.06),
        location=(px, py, LEDGE_Z + 0.02))
    peb = bpy.context.active_object
    peb.name = f"Pebble{i}"
    peb.data.materials.append(M_ROCK_LEDGE)


# ------------------------------------------------------------- goat rig ------
# Pivot sits at the feet. Rotating it sways the whole goat around its footing.
pivot = bpy.data.objects.new("GoatPivot", None)
pivot.empty_display_type = "PLAIN_AXES"
pivot.empty_display_size = 0.3
pivot.location = PIVOT
link_to_scene(pivot)

# Head pivot sits at the base of the neck so the head can tilt down.
head_pivot = bpy.data.objects.new("HeadPivot", None)
head_pivot.empty_display_type = "PLAIN_AXES"
head_pivot.empty_display_size = 0.15
head_pivot.location = PIVOT + Vector((0.6, 0.0, 1.1))
link_to_scene(head_pivot)
set_parent(head_pivot, pivot)

# Body (local coordinates relative to the feet; +X is the head direction).
add_ellipsoid("Body", (0.0, 0.0, 0.78), (0.55, 0.26, 0.30), M_FUR, parent=pivot)
add_ellipsoid("Shoulder", (0.30, 0.0, 0.95), (0.28, 0.27, 0.30), M_FUR, parent=pivot)
add_ellipsoid("Rump", (-0.35, 0.0, 0.80), (0.25, 0.23, 0.25), M_FUR, parent=pivot)
add_ellipsoid("Tail", (-0.62, 0.0, 0.90), (0.05, 0.05, 0.09), M_FUR, parent=pivot)

# Neck and head (children of head_pivot).
add_ellipsoid("Neck", (0.55, 0.0, 1.20), (0.17, 0.15, 0.22), M_FUR,
              rot=(0, 0.6, 0), parent=head_pivot)
add_ellipsoid("Head", (0.78, 0.0, 1.42), (0.20, 0.15, 0.17), M_FUR,
              parent=head_pivot)
add_ellipsoid("Muzzle", (0.95, 0.0, 1.33), (0.10, 0.085, 0.09), M_FUR,
              parent=head_pivot)
add_ellipsoid("EyeL", (0.90, -0.12, 1.46), (0.03, 0.03, 0.03), M_EYE,
              parent=head_pivot)
add_ellipsoid("EyeR", (0.90, 0.12, 1.46), (0.03, 0.03, 0.03), M_EYE,
              parent=head_pivot)
add_cone("Beard", (0.90, 0.0, 1.20), 0.04, 0.01, 0.16,
         (0, math.radians(180 - 25), 0), M_DARK, parent=head_pivot)
add_cone("HornL", (0.70, -0.07, 1.60), 0.035, 0.008, 0.32,
         (0, math.radians(-25), 0), M_DARK, parent=head_pivot)
add_cone("HornR", (0.70, 0.07, 1.60), 0.035, 0.008, 0.32,
         (0, math.radians(-25), 0), M_DARK, parent=head_pivot)

# Legs and split hooves (two toes each, slightly spread).
LEG_RADIUS = 0.055
LEG_LENGTH = 0.50
for leg_name, lx, ly in [
    ("FrontNear", 0.38, -0.08),
    ("FrontFar", 0.38, 0.08),
    ("BackNear", -0.38, -0.08),
    ("BackFar", -0.38, 0.08),
]:
    add_cylinder(f"Leg_{leg_name}", (lx, ly, LEG_LENGTH / 2),
                 LEG_RADIUS, LEG_LENGTH, M_FUR, parent=pivot)
    for toe, spread in [("A", -1), ("B", 1)]:
        add_box(f"Hoof_{leg_name}_{toe}",
                (lx + 0.01 * spread, ly + 0.025 * spread, 0.02),
                (0.07, 0.035, 0.035), M_HOOF,
                rot=(0, 0, math.radians(8 * spread)), parent=pivot)


# ----------------------------------------------------------------- camera ---
target = bpy.data.objects.new("CamTarget", None)
target.empty_display_type = "PLAIN_AXES"
target.location = Vector((0.0, -4.5, 3.4))
link_to_scene(target)

cam_data = bpy.data.cameras.new("GoatCam")
cam_data.lens = 50
cam_data.dof.use_dof = True
cam_data.dof.focus_object = pivot
cam_data.dof.aperture_fstop = 3.2
cam = bpy.data.objects.new("GoatCam", cam_data)
link_to_scene(cam)
scene.camera = cam
track = cam.constraints.new("TRACK_TO")
track.target = target
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"

# Camera keyframes: low wide shot -> orbit -> slow push-in -> pull back.
CAM_KEYS = [
    (1,   (1.8, -11.0, 2.2)),
    (360, (-2.2, -9.0, 3.2)),
    (720, (0.4, -6.4, 3.4)),
    (END, (-0.6, -7.6, 3.9)),
]
for frame, loc in CAM_KEYS:
    cam.location = loc
    cam.keyframe_insert("location", frame=frame)


# --------------------------------------------------------- goat animation ---
# Balance sway: small lean and roll around the feet, changing every ~3 seconds.
sway_frames = list(range(1, END + 1, 72))
for f in sway_frames:
    pivot.rotation_euler = (
        random.uniform(-0.03, 0.03),   # roll (side to side)
        random.uniform(-0.035, 0.035), # lean forward / back
        0.0,
    )
    pivot.keyframe_insert("rotation_euler", frame=f)

# Head: looks down at the edge, then lifts, then looks again.
head_keys = [(1, 0.0), (int(END * 0.40), 0.22), (int(END * 0.62), 0.02),
             (int(END * 0.82), 0.16), (END, 0.0)]
for f, tilt in head_keys:
    head_pivot.rotation_euler = (0.0, tilt, 0.0)
    head_pivot.keyframe_insert("rotation_euler", frame=f)


# ------------------------------------------------------------- lighting ----
bpy.ops.object.light_add(type="SUN", location=(4.0, -6.0, 9.0))
sun = bpy.context.active_object
sun.name = "KeySun"
sun.rotation_euler = (math.radians(55), 0.0, math.radians(-35))
sun.data.energy = 4.0
sun.data.angle = math.radians(2.0)

bpy.ops.object.light_add(type="AREA", location=(-5.0, -9.0, 5.0))
fill = bpy.context.active_object
fill.name = "FillArea"
fill.data.energy = 250
fill.data.size = 6.0

# Sky-coloured world light so shadows aren't pitch black.
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.50, 0.66, 0.92, 1.0)
bg.inputs["Strength"].default_value = 0.9


# ------------------------------------------------------------------ render ---
os.makedirs(OUT, exist_ok=True)
scene.render.filepath = os.path.join(OUT, "frame_")
print(f"Rendering frames {START}-{END} to {OUT}/ ({WIDTH}x{HEIGHT}, {SAMPLES} samples)")
bpy.ops.render.render(animation=True)
print("Done.")
