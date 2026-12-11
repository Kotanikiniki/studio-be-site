# Blender -b -P board.py -- <texdir> <outdir> <mode: still|anim> [frames,...] [width]
# 暗い部屋の壁に貼られた古い世界地図。東京から赤い糸、各国に写真とメモ。
# 懐中電灯が揺れながら、国から国へ移っていく。
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:]
TEX, OUT, MODE = argv[0], argv[1], argv[2]
FRAMES = [int(x) for x in argv[3].split(',')] if len(argv) > 3 and argv[3] else []
W = int(argv[4]) if len(argv) > 4 else 1280
H = round(W * 9 / 16)
os.makedirs(OUT, exist_ok=True)

FPS, SEG, WHIP = 25, 160, 24                    # 1国 6.4 秒、うち最初の 0.96 秒で移動
FONT_U = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
FONT_T = '/System/Library/Fonts/Supplemental/Courier New Bold.ttf'

# code, lat, lon, 伝承名, 写真の置き場所(地図上のずれ m), メモの国名
TARGETS = [
    ('MEX', 19.43, -99.13, 'La Llorona',  (-0.13, 0.02),  'MÉXICO'),
    ('IRL', 53.35, -6.26,  'Bean Sídhe',  (-0.12, 0.05),  'IRELAND'),
    ('GRC', 37.98, 23.73,  'Βρυκόλακας',  (0.09, -0.10),  'GREECE'),
    ('RUS', 55.75, 37.62,  'Баба-яга',    (0.12, 0.05),   'RUSSIA'),
    ('THA', 13.75, 100.50, 'กระสือ',       (-0.12, -0.07), 'THAILAND'),
    ('IDN', -6.21, 106.85, 'Kuntilanak',  (-0.06, -0.12), 'INDONESIA'),
    ('PHL', 14.60, 120.98, 'Manananggal', (0.11, -0.06),  'PHILIPPINES'),
    ('KOR', 37.57, 126.98, '구미호',        (-0.11, 0.07),  'KOREA'),
]
TOKYO = (35.68, 139.69)
MW, MH, MZ = 4.0, 2.0, 1.6                       # 地図の幅・高さ・中心の高さ

def mp(lat, lon, y=-0.004):
    return Vector((lon / 180 * MW / 2, y, MZ + lat / 90 * MH / 2))

random.seed(11)

# ---------- scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, SEG * len(TARGETS)
sc.render.use_motion_blur = True
try: sc.render.motion_blur_shutter = 0.6
except Exception: pass
ee = sc.eevee
for k, v in (('taa_render_samples', 32), ('volumetric_tile_size', '4'), ('volumetric_samples', 48),
             ('use_volumetric_shadows', True), ('volumetric_end', 6.0)):
    try: setattr(ee, k, v)
    except Exception as e: print('skip', k, e)
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.3
except Exception as e: print('look', e)

def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m

def principled(m, col, rough=0.8):
    n = m.node_tree; b = n.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    o = n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(b.outputs[0], o.inputs[0]); return b

def plane(name, w, h, loc, rot=(math.pi / 2, 0, 0), mat=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (w, h, 1)
    if mat: o.data.materials.append(mat)
    return o

def img(name, noncolor=True):
    im = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im

# world: ほぼ真っ黒 + 薄い埃っぽい空気
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wn = world.node_tree
wn.nodes['Background'].inputs[0].default_value = (0.0015, 0.0017, 0.0022, 1)
vol = wn.nodes.new('ShaderNodeVolumePrincipled')
vol.inputs['Density'].default_value = 0.035
vol.inputs['Anisotropy'].default_value = 0.55
pass  # 霧は使わない（ドット状のノイズが出る）

# ---------- 壁 ----------
wall_m = new_mat('wall'); wn_ = wall_m.node_tree; N = wn_.nodes.new
wb = principled(wall_m, (0.05, 0.045, 0.04), 0.95)
wtc = N('ShaderNodeTexCoord'); wno = N('ShaderNodeTexNoise')
wno.inputs['Scale'].default_value = 3.0; wno.inputs['Detail'].default_value = 15; wno.inputs['Roughness'].default_value = 0.7
wn_.links.new(wtc.outputs['Object'], wno.inputs['Vector'])
wr = N('ShaderNodeValToRGB')
wr.color_ramp.elements[0].position = 0.35; wr.color_ramp.elements[0].color = (0.015, 0.012, 0.010, 1)
wr.color_ramp.elements[1].position = 0.7; wr.color_ramp.elements[1].color = (0.09, 0.08, 0.07, 1)
wn_.links.new(wno.outputs['Fac'], wr.inputs['Fac']); wn_.links.new(wr.outputs['Color'], wb.inputs['Base Color'])
wbump = N('ShaderNodeBump'); wbump.inputs['Strength'].default_value = 0.4
wn_.links.new(wno.outputs['Fac'], wbump.inputs['Height']); wn_.links.new(wbump.outputs['Normal'], wb.inputs['Normal'])
plane('wall', 14, 7, (0, 0.002, 1.6), mat=wall_m)

# ---------- 古い世界地図 ----------
map_m = new_mat('map'); mn = map_m.node_tree; M = mn.nodes.new
mb = principled(map_m, (0.5, 0.42, 0.3), 0.9)
uv = M('ShaderNodeTexCoord')
t_land = M('ShaderNodeTexImage'); t_land.image = img('land.png')
t_bord = M('ShaderNodeTexImage'); t_bord.image = img('borders.png')
for t in (t_land, t_bord): mn.links.new(uv.outputs['UV'], t.inputs['Vector'])

def mmath(op, a, b=None):
    n = M('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: mn.links.new(v, n.inputs[i])
    return n.outputs[0]

def mixc(fac, a, b):
    n = M('ShaderNodeMix'); n.data_type = 'RGBA'
    for sock, v in (('Factor', fac), ('A', a), ('B', b)):
        if isinstance(v, (int, float)): n.inputs[sock].default_value = v
        elif isinstance(v, tuple): n.inputs[sock].default_value = (*v, 1)
        else: mn.links.new(v, n.inputs[sock])
    return n.outputs['Result']

# 汚れ・染み
stn = M('ShaderNodeTexNoise'); stn.inputs['Scale'].default_value = 6; stn.inputs['Detail'].default_value = 12; stn.inputs['Roughness'].default_value = 0.65
mn.links.new(uv.outputs['UV'], stn.inputs['Vector'])
str_ = M('ShaderNodeValToRGB')
str_.color_ramp.elements[0].position = 0.45; str_.color_ramp.elements[0].color = (1, 1, 1, 1)
str_.color_ramp.elements[1].position = 0.78; str_.color_ramp.elements[1].color = (0.35, 0.25, 0.16, 1)
mn.links.new(stn.outputs['Fac'], str_.inputs['Fac'])
# 縁の焼け: UV の端ほど暗く
sep = M('ShaderNodeSeparateXYZ'); mn.links.new(uv.outputs['UV'], sep.inputs[0])
def edge(c):
    d = mmath('ABSOLUTE', mmath('SUBTRACT', c, 0.5))
    return mmath('POWER', mmath('MULTIPLY', d, 2.0), 6.0)
burn = mmath('MINIMUM', mmath('ADD', edge(sep.outputs['X']), edge(sep.outputs['Y'])), 1.0)
# 経緯線（30度ごと）
def grid(c, n):
    f = mmath('FRACT', mmath('MULTIPLY', c, n))
    return mmath('LESS_THAN', mmath('ABSOLUTE', mmath('SUBTRACT', f, 0.5)), 0.0018 * n)
gl = mmath('MAXIMUM', grid(sep.outputs['X'], 12), grid(sep.outputs['Y'], 6))
# 折り目
fold = mmath('MAXIMUM',
             mmath('LESS_THAN', mmath('ABSOLUTE', mmath('SUBTRACT', mmath('FRACT', mmath('MULTIPLY', sep.outputs['X'], 4)), 0.5)), 0.0015),
             mmath('LESS_THAN', mmath('ABSOLUTE', mmath('SUBTRACT', sep.outputs['Y'], 0.5)), 0.0015))

paper = (0.52, 0.44, 0.31); landc = (0.36, 0.29, 0.20); ink = (0.06, 0.04, 0.03)
col = mixc(t_land.outputs['Color'], paper, landc)
col = mixc(mmath('MULTIPLY', gl, 0.35), col, (0.25, 0.19, 0.13))
col = mixc(mmath('MULTIPLY', t_bord.outputs['Color'], 0.85), col, ink)
col2 = M('ShaderNodeMix'); col2.data_type = 'RGBA'; col2.blend_type = 'MULTIPLY'
col2.inputs['Factor'].default_value = 1.0; mn.links.new(col, col2.inputs['A']); mn.links.new(str_.outputs['Color'], col2.inputs['B'])
col = col2.outputs['Result']
col = mixc(mmath('MULTIPLY', fold, 0.6), col, (0.18, 0.13, 0.09))
col = mixc(burn, col, (0.05, 0.03, 0.02))
mn.links.new(col, mb.inputs['Base Color'])
mbump = M('ShaderNodeBump'); mbump.inputs['Strength'].default_value = 0.25
mn.links.new(mmath('ADD', mmath('MULTIPLY', stn.outputs['Fac'], 0.6), fold), mbump.inputs['Height'])
mn.links.new(mbump.outputs['Normal'], mb.inputs['Normal'])

bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=80, size=1)
mapo = bpy.context.object; mapo.scale = (MW, MH, 1); mapo.rotation_euler = (math.pi / 2, 0, 0)
mapo.location = (0, -0.003, MZ); mapo.data.materials.append(map_m)
# 紙のうねり
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
for v in mapo.data.vertices:
    v.co.y -= 0.0022 * (math.sin(v.co.x * 3.1) * math.cos(v.co.z * 4.3) + 0.4 * math.sin(v.co.x * 11 + v.co.z * 7))
# UV を正距円筒に（頂点の位置から）
me = mapo.data; uvl = me.uv_layers.active
for poly in me.polygons:
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co
        uvl.data[li].uv = ((v.x / MW) + 0.5, ((v.z) / MH) + 0.5)
mapo.location.z = MZ
bpy.ops.object.shade_smooth()

# ---------- 写真（ぼやけた人影の写った古い写真） ----------
def ghost_mat(seed):
    m = new_mat('ghost%d' % seed); n = m.node_tree; G = n.nodes.new
    b = principled(m, (0, 0, 0), 0.35)
    tc = G('ShaderNodeTexCoord')
    nz = G('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 4
    nz.noise_dimensions = '4D'; nz.inputs['W'].default_value = seed
    n.links.new(tc.outputs['UV'], nz.inputs['Vector'])
    # 人影: 縦長の楕円
    mapn = G('ShaderNodeMapping'); n.links.new(tc.outputs['UV'], mapn.inputs['Vector'])
    fx = random.uniform(0.35, 0.65)
    mapn.vector_type = 'TEXTURE'
    mapn.inputs['Location'].default_value = (fx, 0.42, 0)
    mapn.inputs['Scale'].default_value = (1 / 6.0, 1 / 2.4, 1)
    gr = G('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; n.links.new(mapn.outputs['Vector'], gr.inputs['Vector'])
    gp = G('ShaderNodeMath'); gp.operation = 'POWER'; gp.inputs[1].default_value = 1.8; n.links.new(gr.outputs['Fac'], gp.inputs[0])
    # 頭
    mh = G('ShaderNodeMapping'); n.links.new(tc.outputs['UV'], mh.inputs['Vector'])
    mh.vector_type = 'TEXTURE'
    mh.inputs['Location'].default_value = (fx, 0.80, 0); mh.inputs['Scale'].default_value = (1 / 10, 1 / 10, 1)
    gh = G('ShaderNodeTexGradient'); gh.gradient_type = 'SPHERICAL'; n.links.new(mh.outputs['Vector'], gh.inputs['Vector'])
    fig = G('ShaderNodeMath'); fig.operation = 'MAXIMUM'; n.links.new(gp.outputs[0], fig.inputs[0]); n.links.new(gh.outputs['Fac'], fig.inputs[1])
    # 写真全体: 暗い緑灰のざらつき + 人影 + 周辺減光
    vg = G('ShaderNodeTexGradient'); vg.gradient_type = 'SPHERICAL'
    mv = G('ShaderNodeMapping'); n.links.new(tc.outputs['UV'], mv.inputs['Vector']); mv.vector_type = 'TEXTURE'; mv.inputs['Location'].default_value = (0.5, 0.5, 0); mv.inputs['Scale'].default_value = (0.8, 0.8, 1)
    n.links.new(mv.outputs['Vector'], vg.inputs['Vector'])
    base = G('ShaderNodeMath'); base.operation = 'MULTIPLY_ADD'
    n.links.new(nz.outputs['Fac'], base.inputs[0]); base.inputs[1].default_value = 0.22; base.inputs[2].default_value = 0.05
    v1 = G('ShaderNodeMath'); v1.operation = 'MULTIPLY_ADD'
    n.links.new(fig.outputs[0], v1.inputs[0]); v1.inputs[1].default_value = 1.0; n.links.new(base.outputs[0], v1.inputs[2])
    v2 = G('ShaderNodeMath'); v2.operation = 'MULTIPLY'
    n.links.new(v1.outputs[0], v2.inputs[0]); n.links.new(vg.outputs['Fac'], v2.inputs[1])
    tint = G('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1
    n.links.new(v2.outputs[0], tint.inputs['A']); tint.inputs['B'].default_value = (0.85, 0.9, 0.8, 1)
    n.links.new(tint.outputs['Result'], b.inputs['Base Color'])
    return m

PHOTOS = os.path.join(os.path.dirname(os.path.abspath(TEX)), 'photos')
SWAP = (1, 3, 5, 7)        # 消灯のあと写真が「近づく」国（IRL, RUS, IDN, KOR）
SHADOW = (2, 6)            # 誰かの影が光を横切る国（GRC, PHL）
NEAR = {}

def photo_mat(code, var):
    m = new_mat('photo_%s_%s' % (code, var)); n = m.node_tree
    b = principled(m, (0, 0, 0), 0.35)
    t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(PHOTOS, '%s_%s.png' % (code, var)))
    uvn = n.nodes.new('ShaderNodeTexCoord'); n.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    n.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m

polaroid_m = new_mat('polaroid'); principled(polaroid_m, (0.55, 0.52, 0.46), 0.7)
note_m = new_mat('note'); principled(note_m, (0.62, 0.58, 0.48), 0.9)
tape_m = new_mat('tape'); tb = principled(tape_m, (0.7, 0.64, 0.5), 0.5)
try: tape_m.surface_render_method = 'BLENDED'
except Exception: pass
tb.inputs['Alpha'].default_value = 0.55
ink_m = new_mat('ink'); principled(ink_m, (0.025, 0.02, 0.018), 0.6)
red_ink_m = new_mat('redink'); principled(red_ink_m, (0.45, 0.0, 0.01), 0.5)
pin_m = new_mat('pin'); principled(pin_m, (0.55, 0.0, 0.01), 0.25)
pinb_m = new_mat('pinb'); principled(pinb_m, (0.02, 0.02, 0.02), 0.25)
steel_m = new_mat('steel'); sb = principled(steel_m, (0.6, 0.6, 0.6), 0.3); sb.inputs['Metallic'].default_value = 1
thread_m = new_mat('thread'); principled(thread_m, (0.42, 0.0, 0.01), 0.7)

font_u = bpy.data.fonts.load(FONT_U); font_t = bpy.data.fonts.load(FONT_T)

def text(body, font, size, loc, rot_y, mat):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.font = font; cu.size = size
    cu.align_x = 'LEFT'
    o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (math.pi / 2, rot_y, 0)
    o.data.materials.append(mat); return o

def pin(at, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0009, depth=0.018, location=at + Vector((0, -0.009, 0)), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(steel_m)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.0055, location=at + Vector((0, -0.019, 0)))
    o = bpy.context.object; o.scale = (1, 0.8, 1); o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    return at + Vector((0, -0.016, 0))

def marker_circle(c, r):
    cu = bpy.data.curves.new('mc', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0011
    sp = cu.splines.new('POLY'); n = 64; sp.points.add(n + 6 - 1)
    ph = random.uniform(0, 6.28)
    for i in range(n + 6):                        # 手描きらしく少し重ねて閉じる
        a = ph + i / n * math.tau
        rr = r * (1 + 0.08 * math.sin(a * 3 + ph) + 0.03 * math.sin(a * 7))
        sp.points[i].co = (c.x + math.cos(a) * rr * 1.15, c.y - 0.0035, c.z + math.sin(a) * rr, 1)
    o = bpy.data.objects.new('mc', cu); cu.materials.append(red_ink_m); sc.collection.objects.link(o)

def thread(a, b):
    cu = bpy.data.curves.new('th', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0009; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); n = 40; sp.points.add(n - 1)
    sag = min(0.05, (a - b).length * 0.025)
    for i in range(n):
        t = i / (n - 1); p = a.lerp(b, t)
        p.z -= sag * math.sin(math.pi * t); p.y -= 0.002 * math.sin(math.pi * t)
        sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new('th', cu); cu.materials.append(thread_m); sc.collection.objects.link(o)

tk = pin(mp(*TOKYO), pinb_m)
marker_circle(mp(*TOKYO), 0.03)
text('TOKYO', font_t, 0.012, mp(*TOKYO) + Vector((0.012, -0.004, -0.022)), 0.0, ink_m)

for k, (code, lat, lon, name, off, cname) in enumerate(TARGETS):
    c = mp(lat, lon)
    head = pin(c, pin_m)
    marker_circle(c, 0.035 if code not in ('RUS', 'IDN', 'MEX') else 0.05)
    thread(tk, head)
    # 写真
    rot = random.uniform(-0.14, 0.14)
    pc = c + Vector((off[0], -0.006, off[1]))
    po = plane('pol_' + code, 0.085, 0.102, pc, (math.pi / 2, rot, 0), polaroid_m)
    ph = plane('ph_' + code, 0.074, 0.072, pc + Vector((0, -0.0008, 0)), (math.pi / 2, rot, 0), photo_mat(code, 'far'))
    phn = plane('phn_' + code, 0.074, 0.072, pc, (math.pi / 2, rot, 0), photo_mat(code, 'near'))
    phn.location = pc + Matrix.Rotation(rot, 3, 'Y') @ Vector((0, -0.0012, 0.010)); phn.hide_render = True
    NEAR[k] = phn
    # 写真の位置を枠の上寄せに（回転を考慮）
    ph.location = pc + Matrix.Rotation(rot, 3, 'Y') @ Vector((0, -0.0008, 0.010))
    tape = plane('tape_' + code, 0.045, 0.014, pc + Matrix.Rotation(rot, 3, 'Y') @ Vector((0, -0.0016, 0.05)), (math.pi / 2, rot + random.uniform(-.2, .2), 0), tape_m)
    # 写真の下のメモ
    rot2 = rot + random.uniform(-0.08, 0.08)
    nc = pc + Matrix.Rotation(rot, 3, 'Y') @ Vector((0.004, -0.0024, -0.072))
    plane('note_' + code, 0.092, 0.038, nc, (math.pi / 2, rot2, 0), note_m)
    R2 = Matrix.Rotation(rot2, 3, 'Y')
    text(name, font_u, 0.0115, nc + R2 @ Vector((-0.04, -0.001, 0.001)), rot2, ink_m)
    text(f"{cname}  {abs(lat):.2f}{'N' if lat >= 0 else 'S'} {abs(lon):.2f}{'E' if lon >= 0 else 'W'}", font_t, 0.0048, nc + R2 @ Vector((-0.04, -0.001, -0.011)), rot2, ink_m)

# 新聞の切り抜きを何枚か（地図のまわりに）
clip_m = new_mat('clip'); cn = clip_m.node_tree; C = cn.nodes.new
cbb = principled(clip_m, (0.4, 0.38, 0.33), 0.9)
ctc = C('ShaderNodeTexCoord'); cw = C('ShaderNodeTexWave'); cw.wave_type = 'BANDS'; cw.bands_direction = 'Y'
cw.inputs['Scale'].default_value = 30; cw.inputs['Distortion'].default_value = 0
cn.links.new(ctc.outputs['UV'], cw.inputs['Vector'])
cnz = C('ShaderNodeTexNoise'); cnz.inputs['Scale'].default_value = 90; cn.links.new(ctc.outputs['UV'], cnz.inputs['Vector'])
cm1 = C('ShaderNodeMath'); cm1.operation = 'MULTIPLY'; cn.links.new(cw.outputs['Fac'], cm1.inputs[0]); cn.links.new(cnz.outputs['Fac'], cm1.inputs[1])
cr = C('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.25; cr.color_ramp.elements[0].color = (0.45, 0.42, 0.36, 1)
cr.color_ramp.elements[1].position = 0.45; cr.color_ramp.elements[1].color = (0.06, 0.05, 0.05, 1)
cn.links.new(cm1.outputs[0], cr.inputs['Fac']); cn.links.new(cr.outputs['Color'], cbb.inputs['Base Color'])
for _ in range(26):
    x = random.uniform(-2.3, 2.3); z = random.choice([random.uniform(0.35, 0.62), random.uniform(2.58, 2.85), random.uniform(0.4, 2.8)])
    if abs(x) < 1.9 and 0.62 < z < 2.58: x = random.choice([-1, 1]) * random.uniform(2.05, 2.5)
    plane('clip', random.uniform(0.12, 0.3), random.uniform(0.1, 0.24), (x, -0.004, z), (math.pi / 2, random.uniform(-.12, .12), 0), clip_m)

# 光に浮かぶ埃
dust_m = new_mat('dust'); db = principled(dust_m, (0.9, 0.88, 0.8), 0.5)
bm = bmesh.new()
for _ in range(2500):
    c = Vector((random.uniform(-2.2, 2.2), random.uniform(-0.6, -0.04), random.uniform(0.4, 2.8)))
    s = random.uniform(0.0004, 0.0011)
    vs_ = [bm.verts.new(c + Vector(o) * s) for o in ((1, 0, 0), (-.5, .87, 0), (-.5, -.87, 0), (0, 0, 1.2))]
    for f in ((0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)): bm.faces.new([vs_[i] for i in f])
dm = bpy.data.meshes.new('dust'); bm.to_mesh(dm); dobj = bpy.data.objects.new('dust', dm); dm.materials.append(dust_m); sc.collection.objects.link(dobj)


# ---------- 背後の誰か（カメラには写らず、影だけ落とす） ----------
def silhouette():
    pts = []
    for k in range(24):                       # 頭
        a = math.pi / 2 + k / 23 * math.tau
        pts.append((math.cos(a) * 0.032, 0.115 + math.sin(a) * 0.04))
    pts = pts[:13] + [(-0.016, 0.07), (-0.02, 0.055), (-0.085, 0.035), (-0.1, -0.08), (0.1, -0.08), (0.085, 0.035), (0.02, 0.055), (0.016, 0.07)] + pts[13:]
    bm = bmesh.new(); vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    bm.faces.new(vs); me = bpy.data.meshes.new('occ'); bm.to_mesh(me)
    o = bpy.data.objects.new('occ', me); sc.collection.objects.link(o)
    o.data.materials.append(pinb_m)
    for attr in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
        try: setattr(o, attr, False)
        except Exception: pass
    return o
occ = silhouette(); occ.scale = (0.9, 0.9, 0.9)

# ---------- 照明 ----------
ld = bpy.data.lights.new('flash', 'SPOT'); ld.energy = 9.0; ld.color = (1.0, 0.88, 0.70)
ld.spot_size = math.radians(36); ld.spot_blend = 0.85; ld.shadow_soft_size = 0.02
flash = bpy.data.objects.new('flash', ld); sc.collection.objects.link(flash)
amb = bpy.data.lights.new('amb', 'AREA'); amb.energy = 2.5; amb.size = 3; amb.color = (0.45, 0.55, 0.8)
ambo = bpy.data.objects.new('amb', amb); ambo.location = (0, -2.5, 3.6); ambo.rotation_euler = (math.radians(50), 0, 0); sc.collection.objects.link(ambo)

# ---------- カメラ ----------
cd = bpy.data.cameras.new('cam'); cd.lens = 32; cd.clip_start = 0.01
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.4
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam

def look(obj, pos, aim, roll=0.0):
    obj.location = pos
    fwd = (aim - pos).normalized(); upw = Vector((0, 0, 1))
    right = fwd.cross(upw).normalized(); up = right.cross(fwd).normalized()
    m = Matrix((right, up, -fwd)).transposed()
    obj.rotation_euler = (Matrix.Rotation(roll, 3, fwd) @ m).to_euler()

def shake(t, amp, seed):
    return Vector((sum(math.sin(t * f + seed * p) * a for f, p, a in ((1.3, 1.1, 1), (2.9, 2.3, .5), (7.1, 3.7, .15))),
                   0,
                   sum(math.sin(t * f + seed * p) * a for f, p, a in ((1.1, 4.1, 1), (3.3, 0.7, .5), (8.3, 1.9, .15))))) * amp

def frame_view(i):
    code, lat, lon = TARGETS[i][:3]; off = TARGETS[i][4]
    c = mp(lat, lon)
    mid = c + Vector((off[0] * 0.45, 0, off[1] * 0.25 + 0.045))   # ピンと写真の間、少し上を狙う → ピンは画面下寄り
    side = -0.12 if off[0] > 0 else 0.12
    return mid, Vector((side, 0, -0.06))

def smooth(t): return t * t * (3 - 2 * t)

def pose(f):
    """フレーム f(0 始まり) のカメラ位置・注視点・懐中電灯の注視点・明るさ"""
    n = len(TARGETS); i = (f // SEG) % n; t = f % SEG; T = f / FPS
    aim_i, sv_i = frame_view(i); aim_p, sv_p = frame_view((i - 1) % n)
    dist = 0.62 - 0.08 * smooth(min(1, max(0, (t - WHIP) / (SEG - WHIP))))
    if t < WHIP:
        q = smooth(t / WHIP)
        aim = aim_p.lerp(aim_i, q); sv = sv_p.lerp(sv_i, q)
        dist = 0.54 + (0.62 - 0.54) * q + 0.35 * math.sin(math.pi * q)    # 引いてから寄る
    else:
        aim, sv = aim_i, sv_i
    jit = shake(T, 0.006, 1.0)
    pos = aim + Vector((sv.x, -dist, sv.z)) + jit
    roll = math.radians(2.2) * math.sin(T * 0.7) + math.radians(1.2) * math.sin(T * 1.9)
    # 懐中電灯: カメラより遅れて追いかける
    lag = 4
    tl = max(0, t - lag); ql = smooth(min(1, tl / WHIP))
    faim = aim_p.lerp(aim_i, ql) if t < WHIP + lag else aim_i
    faim = faim + Vector((0, 0, -0.03)) + shake(T * 1.4, 0.012, 3.0)
    # 明滅: 到着直後に数回ちらつく
    e = 1.0
    if WHIP <= t < WHIP + 26:
        k = t - WHIP
        e = 0.05 if k in (2, 3, 7, 11, 12, 13, 19) else (0.5 if k in (8, 20) else 1.0)
    if i in SWAP and 95 <= t < 108:     # 長めに消える → 点いたら写真の中のものが近づいている
        e = 0.0 if t < 104 else (0.25 if t in (104, 106) else 1.0)
    if i in SHADOW and 70 <= t < 140 and (t % 17) in (0, 1):
        e *= 0.6
    return pos, aim, faim, e, roll

def apply_frame(f):
    pos, aim, faim, e, roll = pose(f)
    i = (f // SEG) % len(TARGETS); t = f % SEG
    for k, o in NEAR.items():
        o.hide_render = not (k == i and k in SWAP and t >= 104)
    if i in SHADOW and 60 <= t < 140:
        q = (t - 60) / 80
        occ.location = aim + Vector((0.30 - 0.60 * q, -0.13, -0.10 + 0.006 * math.sin(t * 0.25)))
        occ.rotation_euler = (0, math.radians(-4 + 8 * q), 0)
    else:
        occ.location = (0, -5, -10)
    look(cam, pos, aim, roll)
    cd.dof.focus_distance = (aim - pos).length * 0.98
    fpos = pos + (cam.matrix_world.to_3x3() @ Vector((0.09, -0.07, 0.05)))
    look(flash, fpos, faim)
    ld.energy = 9.0 * e

if MODE == 'still':
    for f in FRAMES:
        apply_frame(f)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, 'board_%04d.png' % f)
        sc.render.image_settings.file_format = 'PNG'
        bpy.ops.render.render(write_still=True)
        print('wrote', f)
else:
    # キーフレームを全部打ってから連番で書き出す
    for f in range(SEG * len(TARGETS)):
        apply_frame(f)
        fr = f + 1
        cam.keyframe_insert('location', frame=fr); cam.keyframe_insert('rotation_euler', frame=fr)
        cd.dof.keyframe_insert('focus_distance', frame=fr)
        flash.keyframe_insert('location', frame=fr); flash.keyframe_insert('rotation_euler', frame=fr)
        ld.keyframe_insert('energy', frame=fr)
        occ.keyframe_insert('location', frame=fr); occ.keyframe_insert('rotation_euler', frame=fr)
        for o in NEAR.values(): o.keyframe_insert('hide_render', frame=fr)
    for o in (cam, flash):
        if o.animation_data and o.animation_data.action:
            try:
                for fc in o.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
            except Exception: pass
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    sc.render.filepath = os.path.join(OUT, 'f_')
    if len(argv) > 5:
        sc.frame_start, sc.frame_end = int(argv[5]), int(argv[6])
    bpy.ops.render.render(animation=True)
    print('anim done')
