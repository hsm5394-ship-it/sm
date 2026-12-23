"""Iced coffee on a cafe table: a photoreal shot built entirely in code (Blender / Cycles).

No image textures, HDRIs or imported models. 1 Blender unit = 10 cm.
  python cafe_glass.py OUTDIR [--frames A-B | --frames 1,72] [--scale 100] [--samples 96]
Frames that already exist in OUTDIR are skipped, so an interrupted render resumes.
"""
import argparse, math, os, random, time
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise

FPS, FRAMES = 24, 144
ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--frames', default=f'1-{FRAMES}')
ap.add_argument('--scale', type=int, default=100)
ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--threads', type=int, default=0)
A = ap.parse_args()
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene


# ---------- helpers ----------
def link(ob, mat=None, smooth=True):
    S.collection.objects.link(ob)
    if mat: ob.data.materials.append(mat)
    if smooth: ob.data.shade_smooth()
    return ob

def mesh_ob(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me), mat, smooth)

def fillet(pts, n=6):
    """Round the corners of an (r, z, radius) polyline."""
    out = []
    for i, (x, y, r) in enumerate(pts):
        p = Vector((x, y))
        if r == 0 or i in (0, len(pts) - 1):
            out.append(p); continue
        a, b = Vector(pts[i-1][:2]) - p, Vector(pts[i+1][:2]) - p
        p0, p2 = p + a.normalized() * r, p + b.normalized() * r
        for k in range(n + 1):
            t = k / n
            out.append(p0 * (1-t)**2 + p * 2*t*(1-t) + p2 * t*t)
    return out

def lathe(name, pts, mat, seg=128):
    """Revolve a profile that starts and ends on the axis."""
    prof = fillet(pts)
    inner = prof[1:-1]
    V = [(0, 0, prof[0].y), (0, 0, prof[-1].y)]
    for p in inner:
        V += [(p.x*math.cos(2*math.pi*k/seg), p.x*math.sin(2*math.pi*k/seg), p.y) for k in range(seg)]
    F, n = [], len(inner)
    for k in range(seg):
        k2 = (k+1) % seg
        F.append((0, 2+k2, 2+k)); F.append((1, 2+(n-1)*seg+k, 2+(n-1)*seg+k2))
        for i in range(n-1):
            F.append((2+i*seg+k, 2+i*seg+k2, 2+(i+1)*seg+k2, 2+(i+1)*seg+k))
    return mesh_ob(name, V, F, mat)

def box(name, c, size, mat, bevel=0.03, rot=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me), mat, False)
    ob.location = c; ob.rotation_euler.z = rot
    return ob

def tube(name, a, b, r, mat, hollow=0.0, seg=32):
    a, b = Vector(a), Vector(b); L = (b-a).length
    if hollow:
        rings = [(r, 0), (r, L), (hollow, L), (hollow, 0)]
    else:
        rings = [(r, 0), (r, L)]
    V, F = [], []
    for q, z in rings: V += [(q*math.cos(2*math.pi*k/seg), q*math.sin(2*math.pi*k/seg), z) for k in range(seg)]
    m = len(rings)
    for i in range(m if hollow else m-1):
        for k in range(seg):
            j, k2 = (i+1) % m, (k+1) % seg
            F.append((i*seg+k, i*seg+k2, j*seg+k2, j*seg+k))
    if not hollow: F += [tuple(range(seg)), tuple(range(seg, 2*seg))]
    ob = mesh_ob(name, V, F, mat, False)
    ob.data.polygons.foreach_set('use_smooth', [len(p.vertices) == 4 for p in ob.data.polygons])
    ob.matrix_world = Matrix.Translation(a) @ (b-a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return ob

class Mat:
    """Tiny node-graph builder."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True
        s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n('ShaderNodeOutputMaterial')
    def n(s, kind, inp={}, **props):
        x = s.t.nodes.new(kind)
        for k, v in props.items(): setattr(x, k, v)
        for k, v in inp.items(): s.set(x.inputs[k], v)
        return x
    def set(s, sock, v):
        if isinstance(v, bpy.types.Node): v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, a, b=0.0, c=0.0):
        x = s.n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)): s.set(x.inputs[i], v)
        return x
    def ramp(s, fac, stops):
        x = s.n('ShaderNodeValToRGB'); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = (*c, 1)
        s.set(x.inputs[0], fac); return x
    def surf(s, sh): s.set(s.out.inputs['Surface'], sh); return s.m

def plain(name, col, rough=0.5, metal=0.0, **extra):
    m = Mat(name)
    return m.surf(m.n('ShaderNodeBsdfPrincipled', {'Base Color': (*col, 1), 'Roughness': rough, 'Metallic': metal, **extra}))

def emit(name, col, power):
    m = Mat(name); return m.surf(m.n('ShaderNodeEmission', {'Color': (*col, 1), 'Strength': power}))

def dielectric(name, ior, shadow, absorb=None, bump=0.0):
    """Refractive for the eye, tinted-transparent for lamp shadow rays (keeps sun noise-free)."""
    m = Mat(name)
    g = m.n('ShaderNodeBsdfGlass', {'IOR': ior, 'Roughness': 0.0, 'Color': (1, 1, 1, 1)})
    if bump:
        nz = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': 9, 'Detail': 3})
        m.set(g.inputs['Normal'], m.n('ShaderNodeBump', {'Height': nz.outputs[0], 'Strength': bump, 'Distance': 0.04}))
    lp = m.n('ShaderNodeLightPath')
    mix = m.n('ShaderNodeMixShader', {0: lp.outputs['Is Shadow Ray'], 1: g, 2: m.n('ShaderNodeBsdfTransparent', {'Color': (*shadow, 1)})})
    if absorb:
        m.set(m.out.inputs['Volume'], m.n('ShaderNodeVolumeAbsorption', {'Color': (*absorb[0], 1), 'Density': absorb[1]}))
    return m.surf(mix)


# ---------- materials ----------
def wood(name, light, mid, dark, plank=1.25, gloss=0.38):
    m = Mat(name)
    sep = m.n('ShaderNodeSeparateXYZ', {0: m.n('ShaderNodeTexCoord').outputs['Object']})
    x, y = sep.outputs[0], sep.outputs[1]
    row = m.math('DIVIDE', y, plank)
    idx = m.math('FLOOR', row); fr = m.math('FRACT', row)
    rand = m.n('ShaderNodeTexWhiteNoise', {'W': idx}, noise_dimensions='1D')
    rv = rand.outputs['Value']
    # each plank samples a different part of the grain, stretched along its length
    vec = m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY_ADD', rv, 37.0, m.math('MULTIPLY', x, 0.16)),
                                      1: m.math('MULTIPLY_ADD', rv, 11.0, y), 2: m.math('MULTIPLY', rv, 5.0)})
    broad = m.n('ShaderNodeTexNoise', {'Vector': vec, 'Scale': 1.3, 'Detail': 3, 'Distortion': 0.5})
    rings = m.math('FRACT', m.math('MULTIPLY', broad.outputs[0], 11.0))
    rings = m.math('POWER', rings, 2.2)
    v2 = m.n('ShaderNodeCombineXYZ', {0: m.math('MULTIPLY_ADD', rv, 9.0, m.math('MULTIPLY', x, 0.8)), 1: m.math('MULTIPLY', y, 26.0)})
    fib = m.n('ShaderNodeTexNoise', {'Vector': v2, 'Scale': 1.6, 'Detail': 6, 'Roughness': 0.65})
    pore = m.ramp(fib.outputs[0], [(0.36, (0, 0, 0)), (0.47, (1, 1, 1))])
    tone = m.math('ADD', m.math('MULTIPLY', rings, 0.42), m.math('MULTIPLY', fib.outputs[0], 0.62))
    tone = m.math('ADD', tone, m.math('MULTIPLY_ADD', rv, 0.24, -0.14))
    col = m.ramp(tone, [(0.12, light), (0.45, mid), (0.88, dark)])
    edge = m.math('MINIMUM', fr, m.math('SUBTRACT', 1.0, fr))
    gap = m.ramp(edge, [(0.0, (0, 0, 0)), (0.013, (1, 1, 1))])
    c2 = m.n('ShaderNodeMixRGB', {0: 1.0, 1: col, 2: m.ramp(pore, [(0, (.55, .5, .45)), (1, (1, 1, 1))])}, blend_type='MULTIPLY')
    c3 = m.n('ShaderNodeMixRGB', {0: 1.0, 1: c2, 2: m.ramp(gap, [(0, (.08, .06, .05)), (1, (1, 1, 1))])}, blend_type='MULTIPLY')
    smudge = m.n('ShaderNodeTexNoise', {'Vector': m.n('ShaderNodeTexCoord').outputs['Object'], 'Scale': 1.7, 'Detail': 5})
    rough = m.math('MULTIPLY_ADD', smudge.outputs[0], 0.35, gloss - 0.17)
    h = m.math('ADD', m.math('MULTIPLY', gap, 1.0), m.math('ADD', m.math('MULTIPLY', pore, 0.10), m.math('MULTIPLY', rings, -0.04)))
    b = m.n('ShaderNodeBump', {'Height': h, 'Strength': 0.55, 'Distance': 0.03})
    return m.surf(m.n('ShaderNodeBsdfPrincipled', {'Base Color': c3, 'Roughness': rough, 'Normal': b}))

def plaster(name, col):
    m = Mat(name); n = m.n('ShaderNodeTexNoise', {'Scale': 0.5, 'Detail': 6, 'Vector': m.n('ShaderNodeTexCoord').outputs['Object']})
    c = m.ramp(n.outputs[0], [(0.3, tuple(v*.75 for v in col)), (0.7, col)])
    return m.surf(m.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.85}))

def cork(name):
    m = Mat(name); co = m.n('ShaderNodeTexCoord').outputs['Object']
    v = m.n('ShaderNodeTexVoronoi', {'Vector': co, 'Scale': 26}); n = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 45, 'Detail': 4})
    grain = m.n('ShaderNodeSeparateColor', {0: v.outputs['Color']}).outputs[0]
    f = m.math('ADD', m.math('MULTIPLY', grain, 0.6), m.math('MULTIPLY', n.outputs[0], 0.4))
    c = m.ramp(f, [(0.12, (.13, .06, .025)), (0.3, (.36, .20, .095)), (0.8, (.55, .34, .18))])
    b = m.n('ShaderNodeBump', {'Height': f, 'Strength': 0.7, 'Distance': 0.012})
    return m.surf(m.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.9, 'Normal': b}))

def leaf_mat():
    m = Mat('leaf'); oi = m.n('ShaderNodeTexCoord').outputs['Object']
    n = m.n('ShaderNodeTexNoise', {'Vector': oi, 'Scale': 1.2})
    c = m.ramp(n.outputs[0], [(0.3, (.035, .10, .015)), (0.7, (.12, .24, .035))])
    return m.surf(m.n('ShaderNodeMixShader', {0: 0.45, 1: m.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .45}),
                                              2: m.n('ShaderNodeBsdfTranslucent', {'Color': c})}))

def outdoors():
    m = Mat('outdoors'); co = m.n('ShaderNodeTexCoord').outputs['Object']
    big = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 0.11, 'Detail': 3})
    fine = m.n('ShaderNodeTexNoise', {'Vector': co, 'Scale': 0.75, 'Detail': 5, 'Roughness': .7})
    z = m.n('ShaderNodeSeparateXYZ', {0: co}).outputs[2]
    f = m.math('ADD', m.math('MULTIPLY', big.outputs[0], .6), m.math('MULTIPLY', fine.outputs[0], .55))
    f = m.math('ADD', f, m.math('MULTIPLY', z, 0.009))
    c = m.ramp(f, [(.44, (.02, .035, .015)), (.55, (.13, .19, .06)), (.63, (.55, .56, .30)), (.72, (1.0, .93, .78))])
    return m.surf(m.n('ShaderNodeEmission', {'Color': c, 'Strength': 4.2}))

GLASS  = dielectric('glass', 1.5, (.93, .95, .95))
WATER  = dielectric('water', 1.33, (.96, .97, .98))
ICE    = dielectric('ice', 1.31, (.93, .95, .97), bump=0.35)
COFFEE = dielectric('coffee', 1.34, (.62, .66, .64), absorb=((.73, .48, .22), 8.0))
TABLE  = wood('table', (.46, .25, .115), (.27, .125, .05), (.10, .042, .017))
DARKWD = plain('dark wood', (.07, .035, .018), .45)
FRAME  = plain('window frame', (.03, .028, .026), .4)
LEAF   = leaf_mat()

# ---------- table and the things on it ----------
box('table', (0, 1.6, -0.2), (16, 8.75, .4), TABLE, .05)
CORK_T = .05
lathe('coaster', [(0, 0, 0), (.56, 0, .012), (.56, CORK_T, .015), (0, CORK_T, 0)], cork('cork'))

RB, RT, H, WALL, BASE = .345, .43, 1.28, .026, .13      # tumbler
Z0 = CORK_T + .001
def r_out(z): return RB + (RT-RB) * max(0, min(1, z/H))
lathe('tumbler', [(0, .015, 0), (RB-.09, .015, .02), (RB-.05, 0, .015), (RB, 0, .035), (RT, H, .012), (RT-WALL, H, .012),
                  (r_out(BASE)-WALL, BASE, .05), (0, BASE-.012, 0)], GLASS, 192).location.z = Z0
LEVEL = 1.03
ov = .005                                                  # coffee overlaps the wall: no air gap
lathe('coffee', [(0, BASE-.012-ov, 0), (r_out(BASE)-WALL+ov, BASE-ov, .05), (r_out(LEVEL)-WALL+ov, LEVEL+.016, .001),
                 (r_out(LEVEL)-WALL-.022, LEVEL, .012), (0, LEVEL, 0)], COFFEE, 192).location.z = Z0

def ice(i, loc, s, rot):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=s)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=s*.17, segments=4, affect='EDGES', profile=.5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for v in bm.verts:
        v.co += v.co.normalized() * (noise.noise(v.co*5 + Vector((i*9, 0, 0)))*.035)*s/.3
    me = bpy.data.meshes.new('ice'); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(f'ice{i}', me), ICE); ob.location = loc; ob.rotation_euler = rot
    return ob
CUBES = [ice(i, (x, y, z+Z0), s, r) for i, (x, y, z, s, r) in enumerate([
    (-.17, -.04, 1.04, .29, (.35, .22, .3)), (.15, -.15, .99, .28, (-.25, .4, 1.0)), (.02, .20, .97, .25, (.5, -.2, .6)),
    (.17, -.02, .66, .27, (.7, .3, .2)), (-.15, -.10, .68, .28, (.2, .8, .9)), (-.03, .13, .42, .24, (.4, .5, .1))])]
ICE0 = [(o.location.copy(), o.rotation_euler.copy()) for o in CUBES]

tube('straw', (-.12, .12, Z0+BASE+.01), (.30, .27, 1.86), .036, plain('straw', (.012, .012, .013), .38), .030)

# small bud vase, softly out of focus behind the glass
VX, VY = 1.05, 2.5
lathe('vase', [(0, 0, 0), (.22, 0, .04), (.36, .38, .16), (.12, .80, .1), (.11, 1.0, .03), (.15, 1.08, .01), (.13, 1.08, .01), (.09, .95, .02), (0, .9, 0)],
      plain('ceramic', (.72, .67, .58), .35)).location = (VX, VY, 0)

def leaf_geo(V, F, base, d, up, L, W):
    d = d.normalized(); s = d.cross(up).normalized(); n = s.cross(d)
    k0, N = len(V), 7
    for i in range(N+1):
        t = i/N; w = W*math.sin(math.pi*t**.8)**.9 if 0 < i < N else .001
        c = base + d*L*t - n*(.25*L*t*t)
        V += [c - s*w + n*w*.35, c, c + s*w + n*w*.35]
    for i in range(N):
        a = k0+3*i; F += [(a, a+1, a+4, a+3), (a+1, a+2, a+5, a+4)]

def sprig(name, base, tip, n, L, W, seed, stem=.012):
    q = random.Random(seed); V, F = [], []
    base, tip = Vector(base), Vector(tip); ax = tip-base
    for i in range(n):
        t = .25 + .75*i/n; a = i*2.4 + q.random()
        d = Vector((math.cos(a), math.sin(a), .35 + q.random()*.5)) + ax.normalized()*.5
        leaf_geo(V, F, ax*t, d, Vector((0, 0, 1)), L*q.uniform(.7, 1.15), W*q.uniform(.8, 1.1))
    ob = mesh_ob(name, V, F, LEAF); ob.location = base
    tube(name+' stem', base, tip, stem, DARKWD, seg=8)
    return ob
SPRIGS = [sprig(f'sprig{i}', (VX, VY, .95), (VX+dx, VY+dy, h), 13, .42, .11, 20+i) for i, (dx, dy, h) in enumerate([(-.35, .1, 2.5), (.4, .3, 2.8), (.15, -.3, 2.2)])]

# ---------- condensation ----------
def unit_drop(nu=14, nv=7):
    V = [(0, 0, 1)]
    for j in range(1, nv+1):
        p = j/nv*math.pi*.62
        V += [(math.sin(p)*math.cos(2*math.pi*k/nu), math.sin(p)*math.sin(2*math.pi*k/nu), math.cos(p)) for k in range(nu)]
    V.append((0, 0, math.cos(math.pi*.62)))
    F = [(0, 1+k, 1+(k+1) % nu) for k in range(nu)]
    for j in range(nv-1):
        for k in range(nu):
            a, b = 1+j*nu, 1+(j+1)*nu; k2 = (k+1) % nu
            F.append((a+k, b+k, b+k2, a+k2))
    last = 1+(nv-1)*nu
    F += [(last+k, len(V)-1, last+(k+1) % nu) for k in range(nu)]
    return np.array(V), F
UV, UF = unit_drop()
drops = []                                                # (angle, z, radius, stretch)
grid = {}
def try_drop(a, z, r):
    gx, gz = int(a*r_out(z)/.05), int(z/.05)
    for i in range(gx-2, gx+3):
        for j in range(gz-2, gz+3):
            for (b, w, q) in grid.get((i, j), ()):
                if math.hypot((a-b)*r_out(z), z-w) < (r+q)*1.02: return
    grid.setdefault((gx, gz), []).append((a, z, r))
    drops.append((a, z, r, rnd.uniform(1.0, 1.25) if r > .012 else 1.0))
def z_rand():                                             # dense where the coffee chills the wall
    while True:
        z = rnd.uniform(.05, 1.2)
        if rnd.random() < (1 if z < LEVEL-.03 else max(.04, 1-(z-LEVEL+.03)*9)): return z
for count, lo, hi in ((60, .016, .026), (420, .009, .016), (3800, .003, .009)):
    for _ in range(count): try_drop(rnd.uniform(0, 2*math.pi), z_rand(), rnd.uniform(lo, hi))

# runners: beads that let go and slide down, swallowing drops on the way
FRONT = -math.pi/2
RUN = [dict(a=FRONT-.38, z0=.93, z1=.20, t0=.9, t1=4.4, r=.027), dict(a=FRONT+.45, z0=.80, z1=.09, t0=2.6, t1=6.0, r=.024),
       dict(a=FRONT+.08, z0=.62, z1=.36, t0=3.7, t1=6.6, r=.021)]
def run_z(q, t):
    u = max(0, min(1, (t-q['t0'])/(q['t1']-q['t0'])))
    u = u - .085*math.sin(u*2*math.pi*3)/ (1.0)*u*(1-u)*2.6   # stick-slip
    return q['z0'] + (q['z1']-q['z0'])*(u*u*(3-2*u))
def run_a(q, z): return q['a'] + .035*math.sin(z*13+q['a']*5) - .035*math.sin(q['z0']*13+q['a']*5)

drop_me = bpy.data.meshes.new('drops'); drop_ob = bpy.data.objects.new('drops', drop_me)
S.collection.objects.link(drop_ob); drop_ob.location.z = Z0
slope = math.atan2(RT-RB, H)
def build_drops(t):
    keep = []
    for (a, z, r, st) in drops:
        eaten = False
        for q in RUN:
            zc = run_z(q, t)
            if zc - q['r']*.5 < z < q['z0'] + q['r'] and abs(a - 2*math.pi*(a > math.pi) - run_a(q, z))*r_out(z) < q['r']*.95 + r*.5: eaten = True
        if not eaten: keep.append((a, z, r, st, 0))
    for q in RUN:
        zc = run_z(q, t); moved = q['z0'] - zc
        keep.append((run_a(q, zc), zc, q['r'], 1.12 + min(.35, moved*2), 1))
        k = 1                                              # tiny beads left in the wake
        while q['z0'] - k*.052 > zc + .06:
            z = q['z0'] - k*.052 + .012*math.sin(k*7.1); keep.append((run_a(q, z)+.006*math.sin(k*3), z, .0055+.0025*math.sin(k*5.3), 1.3, 0)); k += 1
    P = np.array([d[:4] for d in keep]); n = len(P)
    a, z, r, st = P.T
    ca, sa = np.cos(a), np.sin(a); R = RB + (RT-RB)*z/H
    nrm = np.stack([ca*math.cos(slope), sa*math.cos(slope), np.full(n, -math.sin(slope))], 1)
    tan = np.stack([-sa, ca, np.zeros(n)], 1); up = np.cross(nrm, tan)
    c = np.stack([R*ca, R*sa, z], 1) - nrm*(r*.12)[:, None]
    low = np.where(UV[:, 1] < 0, 1.0, 0.0)                 # heavier belly at the bottom
    V = (c[:, None] + tan[:, None]*(UV[:, 0][None]*r[:, None])[..., None]
         + up[:, None]*(UV[:, 1][None]*(r*st)[:, None])[..., None]
         + nrm[:, None]*(UV[:, 2][None]*r[:, None]*(.55+.13*low[None]))[..., None])
    m = len(UV)
    drop_me.clear_geometry()
    drop_me.from_pydata(V.reshape(-1, 3).tolist(), [], [tuple(i+b*m for i in f) for b in range(n) for f in UF])
    if not drop_me.materials: drop_me.materials.append(WATER)
    drop_me.shade_smooth()

# a few spilled drops on the table
for i in range(16):
    a, d, r = rnd.uniform(0, 6.28), rnd.uniform(.64, 1.15), rnd.uniform(.012, .045)
    o = mesh_ob('spill', UV*[r, r*rnd.uniform(.8, 1.2), r*.42], UF, WATER); o.location = (d*math.cos(a), d*math.sin(a), .002)

# ---------- the cafe ----------
FLOOR, WY = -7.4, 25
box('floor', (0, 10, FLOOR-.1), (70, 60, .2), wood('floor', (.24, .14, .075), (.15, .08, .04), (.07, .035, .018), 1.6, .33), 0)
WX0, WX1 = -24, 2.6
wall = plaster('wall', (.50, .36, .25))
box('wall R', (WX1+15, WY, 6), (30, .8, 34), wall, 0)
box('sill', (WX0/2+WX1/2, WY, FLOOR+1.6), (WX1-WX0, 1.0, 3.2), DARKWD, .05)
for x in np.linspace(WX0, WX1, 6): box('mullion', (x, WY, 8), (.42, .6, 34), FRAME, .04)
for z in (4.6, 14.5): box('transom', ((WX0+WX1)/2, WY, z), (WX1-WX0, .5, .36), FRAME, .04)
bd = box('outdoors', (0, 62, 5), (150, .1, 90), outdoors(), 0); bd.visible_shadow = False

def chair(x, y, rot):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, 'Z'); seat = FLOOR+4.5
    p = lambda *v: M @ Vector(v)
    lathe('seat', [(0, 0, 0), (2.0, 0, .1), (2.0, .3, .1), (0, .3, 0)], DARKWD, 48).location = p(0, 0, seat)
    for sx in (-1, 1):
        for sy in (-1, 1): tube('leg', p(sx*1.3, sy*1.3, seat), p(sx*1.7, sy*1.7, FLOOR), .15, DARKWD, seg=12)
    prev = None
    for k in range(13):
        t = math.pi*k/12; v = p(1.7*math.cos(t), 1.7, seat + 4.2*math.sin(t)**.6)
        if prev is not None and (v-prev).length > 1e-4: tube('back', prev, v, .14, DARKWD, seg=12)
        prev = v
def table2(x, y):
    lathe('top', [(0, 0, 0), (3, 0, .1), (3, .3, .1), (0, .3, 0)], DARKWD, 64).location = (x, y, -.35)
    tube('post', (x, y, FLOOR), (x, y, -.3), .25, FRAME)
    lathe('mug', [(0, 0, 0), (.3, 0, .05), (.42, .85, .02), (.38, .85, .02), (.27, .1, .05), (0, .1, 0)], plain('mug', (.8, .78, .72), .3), 48).location = (x-.6, y-.8, -.04)
table2(-3.6, 17); chair(-7.4, 16.6, 1.7); chair(-.9, 19.6, -.7)
table2(6.6, 15); chair(4.2, 18.4, .3)

shelf_cols = [(.75, .70, .62), (.28, .10, .05), (.09, .13, .10), (.55, .35, .16), (.05, .04, .04)]
for z in (1.7, 4.7):
    box('shelf', (10, WY-1.3, z), (13, 1.8, .22), DARKWD, .03)
    for i in range(16):
        c = plain('jar', shelf_cols[rnd.randrange(5)], rnd.uniform(.15, .6)); h, r = rnd.uniform(.8, 2.0), rnd.uniform(.25, .42)
        lathe('jar', [(0, 0, 0), (r, 0, .05), (r, h*.75, .15), (r*.5, h*.85, .05), (r*.5, h, .03), (0, h, 0)], c, 32).location = (4.1+i*.78, WY-1.3, z+.12)
BULB = emit('bulb', (1.0, .56, .22), 42)
for x, y, z in ((2.0, 15.5, 3.7), (4.4, 18.5, 4.2), (6.6, 21, 4.5), (-1.0, 21.5, 5.2)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.27); me = bpy.data.meshes.new('bulb'); bm.to_mesh(me); bm.free()
    link(bpy.data.objects.new('bulb', me), BULB).location = (x, y, z)
    tube('cord', (x, y, z+.25), (x, y, 22), .035, FRAME, seg=8)
    lathe('socket', [(0, 0, 0), (.14, 0, .02), (.12, .45, .02), (0, .45, 0)], plain('brass', (.6, .38, .14), .3, 1), 24).location = (x, y, z+.22)

# ---------- light ----------
SUN_AZ, SUN_EL = math.radians(-27), math.radians(27)      # behind and to the left of the glass
to_sun = Vector((math.sin(SUN_AZ)*math.cos(SUN_EL), math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL)))
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 17; sun.angle = math.radians(.6); sun.color = (1, .83, .62)
so = bpy.data.objects.new('sun', sun); so.rotation_euler = to_sun.to_track_quat('Z', 'Y').to_euler(); S.collection.objects.link(so)

def area(name, loc, target, sx, sy, power, col, cam=False):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, power, col
    o = bpy.data.objects.new(name, l); o.location = loc
    o.rotation_euler = (Vector(loc)-Vector(target)).to_track_quat('Z', 'Y').to_euler(); o.visible_camera = cam
    S.collection.objects.link(o); return o
area('window bounce', (-9, WY-1.2, 8), (0, 0, 0), 20, 22, 2600, (.93, .97, 1)).visible_glossy = False
for i in range(2):                                        # side window: the two bright panes reflected in the glass
    for j in range(2): area('pane', (-9, -3.5+2.5*i, 2.6+3.2*j), (0, -2.2+2.5*i, 1.2+2*j), 2.1, 2.8, 62, (.90, .95, 1))
area('room fill', (8, -10, 9), (0, 0, 0), 9, 9, 330, (1, .84, .68))

w = bpy.data.worlds.new('world'); S.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .55, .48, 1); bg.inputs[1].default_value = .22

# foliage outside the window: throws the dappled, moving shade on the table
BRANCH = []
for i in range(5):
    d = rnd.uniform(27.5, 33) / to_sun.y
    p = to_sun*d + Vector((rnd.uniform(-7, 7), 0, rnd.uniform(-3.5, 5.5)))
    BRANCH.append(sprig(f'branch{i}', p, p + Vector((rnd.uniform(-2.5, 2.5), rnd.uniform(-1, 1), rnd.uniform(-4, -2))), 15, 1.5, .42, 100+i, .05))

# ---------- camera ----------
cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); S.collection.objects.link(co); S.camera = co
cam.lens = 70; cam.dof.use_dof = True; cam.dof.aperture_fstop = .38; cam.dof.aperture_blades = 9   # f/3.8 at this scale
def smooth(u): return u*u*(3-2*u)

def pose(frame):
    t = (frame-1)/FPS; u = (frame-1)/(FRAMES-1); e = .35*u + .65*smooth(u)
    az, dist, h = math.radians(-13 + 21*e), 7.3 - 2.0*e, 2.15 - .55*e
    tgt = Vector((.03, 0, .82 - .06*e))
    pos = Vector((math.sin(az)*dist, -math.cos(az)*dist, h))
    pos += Vector((math.sin(t*1.1)*.012, 0, math.sin(t*1.7+1)*.010))   # breath of a hand-held slider
    co.location = pos; co.rotation_euler = (tgt-pos).to_track_quat('-Z', 'Y').to_euler()
    cam.dof.focus_distance = (tgt-pos).length - .34
    for i, o in enumerate(BRANCH):
        o.rotation_euler = (.07*math.sin(t*1.3+i*1.9), .09*math.sin(t*.9+i*2.3), .10*math.sin(t*1.1+i))
    for i, (o, (l, r)) in enumerate(zip(CUBES, ICE0)):
        s = 1/(1+math.exp(-(t-2.3)*9)) if i < 3 else 0       # the top cubes settle once
        wob = math.exp(-max(0, t-2.3)*1.6)*math.sin(max(0, t-2.3)*9) if i < 3 else 0
        o.location = l + Vector((0, 0, -.022*s + .006*wob + .0025*math.sin(t*1.5+i*2)))
        o.rotation_euler = (r.x + .05*s + .012*wob, r.y - .04*s*(1 if i % 2 else -1), r.z + .02*math.sin(t*.5+i))
    build_drops(t)

# ---------- render ----------
R = S.render; R.engine = 'CYCLES'; c = S.cycles
c.device = 'CPU'; c.samples = A.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
c.max_bounces = 18; c.diffuse_bounces = 2; c.glossy_bounces = 5; c.transmission_bounces = 16; c.transparent_max_bounces = 24; c.volume_bounces = 0
c.sample_clamp_indirect = 4; c.blur_glossy = 1.0
R.resolution_x, R.resolution_y, R.resolution_percentage = 1080, 1920, A.scale
R.use_persistent_data = True
if A.threads: R.threads_mode, R.threads = 'FIXED', A.threads
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = 0.0
R.image_settings.file_format = 'PNG'; R.image_settings.color_depth = '16'

os.makedirs(A.out, exist_ok=True)
frames = []
for part in A.frames.split(','):
    a, _, b = part.partition('-'); frames += range(int(a), int(b or a)+1)
for f in frames:
    path = os.path.abspath(os.path.join(A.out, f'{f:04d}.png'))
    if os.path.exists(path): continue
    t = time.time(); c.seed = f; pose(f)
    R.filepath = path[:-4] + '.part.png'; bpy.ops.render.render(write_still=True)
    os.replace(R.filepath, path); print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
