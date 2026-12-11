# Blender -b -P bake_map.py -- <geojson> <outdir>
# 経緯度そのままの平面に国のポリゴンを並べ、正射影カメラで正距円筒図法のテクスチャを焼く。
import bpy, json, sys, os

argv = sys.argv[sys.argv.index('--') + 1:]
GEO, OUT = argv[0], argv[1]
W = int(argv[2]) if len(argv) > 2 else 8192
os.makedirs(OUT, exist_ok=True)
TARGETS = ['MEX', 'THA', 'RUS', 'PHL', 'IRL', 'KOR', 'IDN', 'GRC', 'JPN']

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        sc.render.engine = eng; break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y = W, W // 2
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'BW'
sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = False
try:
    sc.eevee.taa_render_samples = 16
except Exception:
    pass

world = bpy.data.worlds.new('w'); sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)

cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 360
cam = bpy.data.objects.new('cam', cam_data); cam.location = (0, 0, 50)
sc.collection.objects.link(cam); sc.camera = cam

mat = bpy.data.materials.new('white'); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
em = nt.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])

data = json.load(open(GEO))

def make_curve(name, polys, fill=True, bevel=0.0):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'
    cu.fill_mode = 'BOTH' if fill else 'NONE'
    cu.bevel_depth = bevel
    for poly in polys:
        for ring in poly:
            sp = cu.splines.new('POLY'); sp.points.add(len(ring) - 1)
            for i, (x, y) in enumerate(ring):
                sp.points[i].co = (x, y, 0, 1)
            sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat)
    sc.collection.objects.link(ob)
    return ob

objs = {}
for f in data['features']:
    g = f['geometry']; code = f['properties']['ADM0_A3']
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    objs[code] = (make_curve('f_' + code, polys, True), make_curve('b_' + code, polys, False, 0.035))

def render(name, show):
    for code, (fo, bo) in objs.items():
        fo.hide_render = not show(code, 'fill'); bo.hide_render = not show(code, 'border')
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('wrote', name)

render('land', lambda c, k: k == 'fill')
render('borders', lambda c, k: k == 'border')
for t in TARGETS:
    render('hl_' + t, lambda c, k, t=t: c == t and k == 'fill')
