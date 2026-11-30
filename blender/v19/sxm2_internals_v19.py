# -*- coding: utf-8 -*-
"""
Detailed Blender 4.4 internal hardware builder for SlabBoard V19 Showcase:
  1) Dual-V100-SXM2 Explosion Internals using EXACT real NVIDIA Tesla V100 SXM2 coordinates (#65):
     - SXM2 module: 140.0 x 78.0 mm
     - Amphenol ICC MEG-Array 74221-101LF (400-pin): 56.80 x 17.34 mm rotated 90 deg
       at (-32.95, 0.0) and (+32.95, 0.0) -> exact 65.89 mm center-to-center spacing!
     - 8x SXM2 standoff/heatsink holes (dia 4.4 mm):
       Inner 4: (+-32.95, +-34.48), Outer 4: (+-65.50, +-34.03)
     - 2x Alignment guide pins: (-61.93, -5.97) round, (+63.66, -5.97) slot
     - 100% Stealth Black Cooling: Black anodized heatsinks (#101012) + 2x Noctua chromax.black (#141414)
       (ZERO raw copper, ZERO brown/beige Noctua!)
  2) Macro-detail SlabLink_V17 connector (Samtec SEARAY 80-pin ENIG gold + 48V mPOWER blades + anodized gunmetal bevel frame)
     for Scene 2 TPU-Cap peel close-up.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

MM = 0.001


def rcham(w, d, k, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    k = max(0.05, min(k, hw - 0.02, hd - 0.02))
    pts = [
        (-hw + k, -hd), (hw - k, -hd), (hw, -hd + k), (hw, hd - k),
        (hw - k, hd), (-hw + k, hd), (-hw, hd - k), (-hw, -hd + k),
    ]
    return [(x + cx, y + cy) for x, y in pts]


def rround(w, d, r, n=6, cx=0.0, cy=0.0):
    hw, hd = w / 2.0, d / 2.0
    r = max(0.05, min(r, hw - 0.02, hd - 0.02))
    pts = []
    for qx, qy, a0 in ((hw - r, -hd + r, -90), (hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180)):
        for i in range(n):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((qx + r * math.cos(a) + cx, qy + r * math.sin(a) + cy))
    return pts


def circle(r, n=28, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n)) for i in range(n)]


def to3(axis, u, v, a, c=(0.0, 0.0, 0.0)):
    if axis == 'Z':
        return ((c[0] + u) * MM, (c[1] + v) * MM, a * MM)
    if axis == 'Y':
        return ((c[0] + u) * MM, a * MM, (c[2] + v) * MM)
    return (a * MM, (c[1] + u) * MM, (c[2] + v) * MM)


def loft_bm(bm, rings, axis='Z', c=(0.0, 0.0, 0.0), caps=(True, True)):
    vs = [[bm.verts.new(to3(axis, u, v, a, c)) for (u, v) in pts] for pts, a in rings]
    n = len(rings[0][0])
    faces = []
    for A, B in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
    if caps[0]:
        faces.append(bm.faces.new(list(reversed(vs[0]))))
    if caps[1]:
        faces.append(bm.faces.new(vs[-1]))
    return faces


def prism_bm(bm, pts, a0, a1, axis='Z', c=(0.0, 0.0, 0.0)):
    return loft_bm(bm, [(pts, a0), (pts, a1)], axis, c)


def box_bm(bm, x0, x1, y0, y1, z0, z1):
    return prism_bm(bm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def frame_bm(bm, outer, inner, a0, a1, axis='Z', c=(0.0, 0.0, 0.0)):
    O0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in outer]
    O1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in outer]
    I0 = [bm.verts.new(to3(axis, u, v, a0, c)) for u, v in inner]
    I1 = [bm.verts.new(to3(axis, u, v, a1, c)) for u, v in inner]
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((O0[i], O0[j], O1[j], O1[i]))
        bm.faces.new((I0[j], I0[i], I1[i], I1[j]))
        bm.faces.new((O0[j], O0[i], I0[i], I0[j]))
        bm.faces.new((O1[i], O1[j], I1[j], I1[i]))


def mk_obj(sc, name, bm, mats, parent=None, smooth=False):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if parent:
        ob.parent = parent
    return ob


def mk_empty(sc, name, loc_mm=(0.0, 0.0, 0.0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.02
    sc.collection.objects.link(e)
    e.location = (loc_mm[0] * MM, loc_mm[1] * MM, loc_mm[2] * MM)
    if parent:
        e.parent = parent
    return e


def _mat(name, color, metal=0.0, rough=0.45, spec=0.45, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if coat > 0 and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.18
    return m


def get_hw_mats():
    return {
        "pcb_blk":   _mat("V19_PCB_Black_ENIG", (0.004, 0.0045, 0.005), metal=0.0, rough=0.34, spec=0.35, coat=0.28),
        "gold":      _mat("V19_ENIG_Gold",      (0.98, 0.76, 0.32),     metal=1.0, rough=0.20, spec=0.60),
        "lcp":       _mat("V19_MEGArray_LCP",   (0.46, 0.42, 0.35),     metal=0.0, rough=0.52, spec=0.32),
        "searay":    _mat("V19_Samtec_Black",   (0.014, 0.015, 0.017),  metal=0.0, rough=0.38, spec=0.40),
        "gunmetal":  _mat("V19_Anod_Gunmetal",  (0.048, 0.052, 0.060),  metal=0.88, rough=0.26, spec=0.55),
        "sxm_sub":   _mat("V19_SXM2_Substrate", (0.006, 0.015, 0.010),  metal=0.0, rough=0.34, spec=0.36, coat=0.18),
        "interposer":_mat("V19_GV100_Interposer",(0.022, 0.024, 0.028), metal=0.12, rough=0.40),
        "silicon":   _mat("V19_GV100_Die",      (0.18, 0.21, 0.26),     metal=0.88, rough=0.10, spec=0.65),
        "hbm2":      _mat("V19_HBM2_Stack",     (0.055, 0.058, 0.068),  metal=0.55, rough=0.22, spec=0.55),
        "ic_blk":    _mat("V19_IC_Package",     (0.015, 0.016, 0.018),  metal=0.0, rough=0.40),
        "hs_blk":    _mat("V19_Heatsink_Black", (0.012, 0.013, 0.015),  metal=0.90, rough=0.32, spec=0.50),
        "hs_edge":   _mat("V19_Heatsink_Edge",  (0.032, 0.034, 0.040),  metal=0.92, rough=0.24, spec=0.55),
        "chromax":   _mat("V19_Noctua_Chromax", (0.014, 0.0145, 0.016), metal=0.0, rough=0.50, spec=0.35),
        "chromax_bl":_mat("V19_Chromax_Blade",  (0.020, 0.021, 0.024),  metal=0.05, rough=0.40, spec=0.42),
        "pad_grey":  _mat("V19_Chromax_AntiVib",(0.038, 0.040, 0.045),  metal=0.0, rough=0.82, spec=0.20),
        "steel":     _mat("V19_Steel_Shield",   (0.55, 0.56, 0.59),     metal=0.96, rough=0.26, spec=0.55),
        "screw_blk": _mat("V19_Black_Oxide_M3", (0.018, 0.019, 0.022),  metal=0.85, rough=0.32, spec=0.48),
        "cap_blue":  _mat("V19_Polymer_Cap",    (0.06, 0.22, 0.52),     metal=0.35, rough=0.28, spec=0.48),
        "xt90":      _mat("V19_XT90_Yellow",    (0.88, 0.58, 0.04),     metal=0.0, rough=0.36, spec=0.40),
        "silk":      _mat("V19_Silkscreen",     (0.82, 0.84, 0.88),     metal=0.0, rough=0.50),
    }


def build_dual_sxm2_internals(sc, parent, pcb_w=195.0, pcb_d=175.0,
                              gpu_cx=-16.0, gpu_ys=(-43.5, 43.5),
                              fan_size=110.0, fan_thick=22.0,
                              pcb_top_img=None):
    """
    Builds the 4 internal exploded layers of the V19 Dual-V100-SXM2 Dock inside `parent`:
      - layer_pcb: Real-proportioned black 6L 2oz V19 PCB (exact 65.89 mm MEG-Array spacing!)
      - layer_sxm: 2x pure 140 x 78 mm NVIDIA Tesla V100 SXM2 modules
      - layer_hs:  2x Black anodized cross-flow server heatsinks (ZERO raw copper!)
      - layer_fan: 2x Noctua chromax.black NF-A12x25 matte-black fans (ZERO brown/beige!)
    Returns dict of layer Empties keyed by 'pcb', 'sxm', 'hs', 'fan'.
    """
    M = get_hw_mats()

    # Exact real NVIDIA V100 SXM2 coordinates relative to each module center (0, 0):
    CONN_XS = (-32.95, +32.95)  # 65.89 mm pitch!
    CONN_W, CONN_L = 17.34, 56.80  # rotated 90 deg -> 56.80 along 78 mm Y-axis
    HOLES_INNER = [(-32.95, -34.48), (-32.95, 34.48), (32.95, -34.48), (32.95, 34.48)]
    HOLES_OUTER = [(-65.50, -34.03), (-65.50, 34.03), (65.50, -34.03), (65.50, 34.03)]
    ALL_HOLES = HOLES_INNER + HOLES_OUTER
    ALIGN_PINS = [(-61.93, -5.97), (63.66, -5.97)]

    # ------------------------------------------------------------------
    # LAYER 1: Real-Proportioned Black 6L 2oz SlabGPU_V100_SXM2_Dual PCB
    # ------------------------------------------------------------------
    L_PCB = mk_empty(sc, "DualSXM2_Layer_PCB", (0, 0, 8.0), parent)

    bm = bmesh.new()
    box_bm(bm, -pcb_w / 2.0, pcb_w / 2.0, -pcb_d / 2.0, pcb_d / 2.0, 0.0, 2.0)
    pcb_ob = mk_obj(sc, "DualSXM2_PCB_Body", bm, M["pcb_blk"], L_PCB)

    # Optional crisp KiCad PCB top-surface texture overlay plane (+0.08 mm above PCB)
    if pcb_top_img and os.path.exists(pcb_top_img):
        mat_tex = bpy.data.materials.new("V19_DualSXM2_KiCad_Tex")
        mat_tex.use_nodes = True
        nt = mat_tex.node_tree
        bs = nt.nodes["Principled BSDF"]
        bs.inputs["Roughness"].default_value = 0.34
        if "Coat Weight" in bs.inputs:
            bs.inputs["Coat Weight"].default_value = 0.25
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = bpy.data.images.load(pcb_top_img, check_existing=True)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])
        nt.links.new(ti.outputs["Color"], bs.inputs["Base Color"])

        bm_t = bmesh.new()
        uv = bm_t.loops.layers.uv.new("UVMap")
        v0 = bm_t.verts.new((-pcb_w / 2.0 * MM, -pcb_d / 2.0 * MM, 2.06 * MM))
        v1 = bm_t.verts.new((pcb_w / 2.0 * MM, -pcb_d / 2.0 * MM, 2.06 * MM))
        v2 = bm_t.verts.new((pcb_w / 2.0 * MM, pcb_d / 2.0 * MM, 2.06 * MM))
        v3 = bm_t.verts.new((-pcb_w / 2.0 * MM, pcb_d / 2.0 * MM, 2.06 * MM))
        f = bm_t.faces.new((v0, v1, v2, v3))
        for lp, uvc in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[uv].uv = uvc
        mk_obj(sc, "DualSXM2_PCB_TopTex", bm_t, mat_tex, L_PCB)

    # 4x Real-positioned Amphenol 400-pin MEG-Array sockets + ENIG gold pads + 16x standoff rings
    bm_lcp = bmesh.new()
    bm_gold = bmesh.new()
    bm_silk = bmesh.new()
    for my in gpu_ys:
        # White silkscreen module outline (140 x 78 mm)
        for sx0, sx1, sy0, sy1 in (
            (gpu_cx - 70.0, gpu_cx + 70.0, my - 39.0, my - 38.4),
            (gpu_cx - 70.0, gpu_cx + 70.0, my + 38.4, my + 39.0),
            (gpu_cx - 70.0, gpu_cx - 69.4, my - 39.0, my + 39.0),
            (gpu_cx + 69.4, gpu_cx + 70.0, my - 39.0, my + 39.0),
        ):
            box_bm(bm_silk, sx0, sx1, sy0, sy1, 2.04, 2.16)

        # Two 400-pin MEG-Arrays at exact +-32.95 mm (65.89 mm center spacing!), 56.80 x 17.34 mm
        for dx in CONN_XS:
            cx = gpu_cx + dx
            box_bm(bm_lcp, cx - CONN_W / 2.0, cx + CONN_W / 2.0, my - CONN_L / 2.0, my + CONN_L / 2.0, 2.0, 6.2)
            # Inner ENIG gold contact array recessed strip
            box_bm(bm_gold, cx - 5.7, cx + 5.7, my - 24.8, my + 24.8, 6.15, 6.45)

        # 8x real SXM2 standoff rings (OD 7.4 mm ENIG gold pad + steel collar)
        for hx, hy in ALL_HOLES:
            prism_bm(bm_gold, circle(3.7, 20, gpu_cx + hx, my + hy), 2.02, 2.35, 'Z')
        # 2x alignment pin pads
        for ax, ay in ALIGN_PINS:
            prism_bm(bm_gold, circle(2.4, 16, gpu_cx + ax, my + ay), 2.02, 5.2, 'Z')

    # Right-side power & OCuLink I/O zone on PCB (XT90, 2x EPS-8, 2x OCuLink 4i, polymer caps)
    px_right = pcb_w / 2.0 - 16.0
    bm_xt = bmesh.new()
    box_bm(bm_xt, px_right - 9.0, px_right + 9.0, -10.5, 10.5, 2.0, 14.5)
    mk_obj(sc, "DualSXM2_XT90", bm_xt, M["xt90"], L_PCB)

    bm_io = bmesh.new()
    bm_sh = bmesh.new()
    bm_cap = bmesh.new()
    for ey in (-38.0, 38.0):
        # EPS-8-pin black connector
        box_bm(bm_io, px_right - 8.5, px_right + 8.5, ey - 10.5, ey + 10.5, 2.0, 14.5)
    for oy in (-62.0, 62.0):
        # OCuLink SFF-8612 4i metal-shielded port
        box_bm(bm_sh, px_right - 6.0, px_right + 9.0, oy - 7.0, oy + 7.0, 2.0, 9.2)
    # 6x solid polymer caps along power bus
    for cy_c in (-52.0, -24.0, -16.0, 16.0, 24.0, 52.0):
        prism_bm(bm_cap, circle(4.2, 20, px_right - 18.0, cy_c), 2.0, 11.5, 'Z')
        prism_bm(bm_sh, circle(3.6, 20, px_right - 18.0, cy_c), 11.4, 11.9, 'Z')

    mk_obj(sc, "DualSXM2_MEGArray_LCP", bm_lcp, M["lcp"], L_PCB)
    mk_obj(sc, "DualSXM2_ENIG_Gold", bm_gold, M["gold"], L_PCB)
    mk_obj(sc, "DualSXM2_Silkscreen", bm_silk, M["silk"], L_PCB)
    mk_obj(sc, "DualSXM2_EPS8", bm_io, M["searay"], L_PCB)
    mk_obj(sc, "DualSXM2_OCuLink_Shield", bm_sh, M["steel"], L_PCB)
    mk_obj(sc, "DualSXM2_Polymer_Caps", bm_cap, M["cap_blue"], L_PCB, smooth=True)

    # ------------------------------------------------------------------
    # LAYER 2: 2x Pure 140 x 78 mm NVIDIA Tesla V100 SXM2 GPU Modules
    # ------------------------------------------------------------------
    L_SXM = mk_empty(sc, "DualSXM2_Layer_GPUs", (0, 0, 14.5), parent)

    bm_sub = bmesh.new()
    bm_int = bmesh.new()
    bm_die = bmesh.new()
    bm_hbm = bmesh.new()
    bm_vrm = bmesh.new()
    bm_gld = bmesh.new()

    for my in gpu_ys:
        # 140.0 x 78.0 x 2.4 mm SXM2 module PCB
        box_bm(bm_sub, gpu_cx - 70.0, gpu_cx + 70.0, my - 39.0, my + 39.0, 0.0, 2.4)
        # 8x real SXM2 gold mounting rings on top surface
        for hx, hy in ALL_HOLES:
            prism_bm(bm_gld, circle(3.6, 20, gpu_cx + hx, my + hy), 2.38, 2.75, 'Z')
        # Central 56 x 56 mm GV100 organic interposer + metallic stiffener ring
        box_bm(bm_int, gpu_cx - 27.5, gpu_cx + 27.5, my - 27.5, my + 27.5, 2.4, 3.8)
        # Massive 815 mm^2 GV100 silicon die (29.0 x 28.0 mm)
        box_bm(bm_die, gpu_cx - 14.5, gpu_cx + 14.5, my - 14.0, my + 14.0, 3.8, 5.1)
        # 4x HBM2 memory stacks (2 left, 2 right of GV100 die -> 32 GB HBM2 per chip!)
        for sx in (-1, 1):
            for sy in (-1, 1):
                hx_ = gpu_cx + sx * 20.5
                hy_ = my + sy * 8.2
                box_bm(bm_hbm, hx_ - 4.0, hx_ + 4.0, hy_ - 5.6, hy_ + 5.6, 3.8, 5.05)
        # Multi-phase DrMOS VRM & choke banks flanking both sides of the GV100 interposer
        for sx in (-1, 1):
            for vi in range(6):
                vy = my - 22.5 + vi * 9.0
                vx = gpu_cx + sx * 42.0
                box_bm(bm_vrm, vx - 4.2, vx + 4.2, vy - 3.6, vy + 3.6, 2.4, 5.4)
                vx2 = gpu_cx + sx * 53.5
                box_bm(bm_vrm, vx2 - 2.8, vx2 + 2.8, vy - 2.6, vy + 2.6, 2.4, 4.1)

    mk_obj(sc, "DualSXM2_Substrates", bm_sub, M["sxm_sub"], L_SXM)
    mk_obj(sc, "DualSXM2_Interposers", bm_int, M["interposer"], L_SXM)
    mk_obj(sc, "DualSXM2_GV100_Dies", bm_die, M["silicon"], L_SXM)
    mk_obj(sc, "DualSXM2_HBM2_Stacks", bm_hbm, M["hbm2"], L_SXM)
    mk_obj(sc, "DualSXM2_VRMs", bm_vrm, M["ic_blk"], L_SXM)
    mk_obj(sc, "DualSXM2_MountRings", bm_gld, M["gold"], L_SXM)

    # ------------------------------------------------------------------
    # LAYER 3: 2x Black Anodized Cross-Flow Server Heatsinks (#101012, ZERO raw copper!)
    # ------------------------------------------------------------------
    L_HS = mk_empty(sc, "DualSXM2_Layer_Heatsinks", (0, 0, 20.5), parent)

    bm_hs = bmesh.new()
    bm_top = bmesh.new()
    bm_scr = bmesh.new()
    for my in gpu_ys:
        # Vapor-chamber base coldplate (black-nickel / anodized black)
        box_bm(bm_hs, gpu_cx - 69.0, gpu_cx + 69.0, my - 37.5, my + 37.5, 0.0, 4.2)
        # Dense 2.4 mm pitch cross-flow black anodized fins (running along Y for front-to-back flow!)
        n_fins = 52
        for fi in range(n_fins):
            fx = gpu_cx - 66.0 + fi * (132.0 / (n_fins - 1))
            box_bm(bm_hs, fx - 0.55, fx + 0.55, my - 36.5, my + 36.5, 4.2, 23.0)
        # Sleek anodized top bridge straps across heatsink (gives crisp specular edges!)
        box_bm(bm_top, gpu_cx - 67.5, gpu_cx + 67.5, my - 37.0, my - 33.5, 22.8, 24.0)
        box_bm(bm_top, gpu_cx - 67.5, gpu_cx + 67.5, my + 33.5, my + 37.0, 22.8, 24.0)
        # 8x black spring-loaded M3 mounting bosses aligned directly to real SXM2 holes!
        for hx, hy in ALL_HOLES:
            prism_bm(bm_scr, circle(3.2, 16, gpu_cx + hx, my + hy), 0.0, 25.0, 'Z')

    mk_obj(sc, "DualSXM2_BlackHeatsinks", bm_hs, M["hs_blk"], L_HS)
    mk_obj(sc, "DualSXM2_HeatsinkTopRails", bm_top, M["hs_edge"], L_HS)
    mk_obj(sc, "DualSXM2_SpringScrews", bm_scr, M["screw_blk"], L_HS, smooth=True)

    # ------------------------------------------------------------------
    # LAYER 4: 2x Noctua chromax.black NF-A12x25 Matte-Black Fans (#141414!)
    # ------------------------------------------------------------------
    L_FAN = mk_empty(sc, "DualSXM2_Layer_ChromaxFans", (0, 0, 46.5), parent)

    bm_fr = bmesh.new()
    bm_bl = bmesh.new()
    bm_av = bmesh.new()

    fan_xs = (-fan_size * 0.52, +fan_size * 0.52)
    for fcx in fan_xs:
        fcy = 0.0
        out = rround(fan_size, fan_size, fan_size * 0.085, 6)
        r_in = fan_size * 0.455
        inn = [(r_in * math.cos(math.atan2(v, u)), r_in * math.sin(math.atan2(v, u))) for u, v in out]
        frame_bm(bm_fr, out, inn, 0.0, fan_thick, 'Z', (fcx, fcy, 0.0))

        # 4x subtle dark-grey anti-vibration rubber corner pads (signature chromax.black look!)
        pad_off = fan_size * 0.435
        for sx in (-1, 1):
            for sy in (-1, 1):
                box_bm(bm_av, fcx + sx * pad_off - 7.5, fcx + sx * pad_off + 7.5,
                       fcy + sy * pad_off - 7.5, fcy + sy * pad_off + 7.5, -0.8, 1.2)
                box_bm(bm_av, fcx + sx * pad_off - 7.5, fcx + sx * pad_off + 7.5,
                       fcy + sy * pad_off - 7.5, fcy + sy * pad_off + 7.5, fan_thick - 1.2, fan_thick + 0.8)

        # Central Sterrox matte-black hub + 9 swept precision blades
        r_hub = fan_size * 0.175
        prism_bm(bm_bl, circle(r_hub, 24, fcx, fcy), 2.5, fan_thick - 2.0, 'Z')
        n_blades = 9
        for bi in range(n_blades):
            a0 = 2.0 * math.pi * bi / n_blades
            # Twisted airfoil blade quad-strip from hub to outer rim
            pts_b = []
            for ri_k in range(5):
                t = ri_k / 4.0
                rr = r_hub * 0.92 + (r_in * 0.96 - r_hub * 0.92) * t
                ang = a0 + 0.38 * t
                w_ang = 0.24 * (1.0 - 0.15 * t)
                z_lo = 4.0 + 3.0 * t
                z_hi = fan_thick - 4.5 - 2.0 * t
                p1 = (fcx + rr * math.cos(ang - w_ang), fcy + rr * math.sin(ang - w_ang), z_lo)
                p2 = (fcx + rr * math.cos(ang + w_ang), fcy + rr * math.sin(ang + w_ang), z_hi)
                pts_b.append((p1, p2))
            for k in range(len(pts_b) - 1):
                a1, a2 = pts_b[k]
                b1, b2 = pts_b[k + 1]
                # Give blades 1.2 mm solid thickness via tiny quad
                v0 = bm_bl.verts.new((a1[0] * MM, a1[1] * MM, a1[2] * MM))
                v1 = bm_bl.verts.new((a2[0] * MM, a2[1] * MM, a2[2] * MM))
                v2 = bm_bl.verts.new((b2[0] * MM, b2[1] * MM, b2[2] * MM))
                v3 = bm_bl.verts.new((b1[0] * MM, b1[1] * MM, b1[2] * MM))
                bm_bl.faces.new((v0, v1, v2, v3))

        # 4x thin stator struts underneath
        for si in range(4):
            ang = math.radians(45 + si * 90)
            c_, s_ = math.cos(ang), math.sin(ang)
            box_bm(bm_fr, fcx + c_ * r_hub - 1.5, fcx + c_ * r_in + 1.5,
                   fcy + s_ * r_hub - 1.5, fcy + s_ * r_in + 1.5, 0.5, 2.5)

    mk_obj(sc, "DualSXM2_Chromax_Frames", bm_fr, M["chromax"], L_FAN)
    mk_obj(sc, "DualSXM2_Chromax_Blades", bm_bl, M["chromax_bl"], L_FAN, smooth=True)
    mk_obj(sc, "DualSXM2_Chromax_Pads", bm_av, M["pad_grey"], L_FAN)

    return {
        "pcb": L_PCB,
        "sxm": L_SXM,
        "hs": L_HS,
        "fan": L_FAN,
    }


def build_slablink_gold_detail(sc, parent, cx=-52.0, cy=38.0, z_top=22.0):
    """
    Hyper-detailed ENIG-gold SlabLink_V17 connector recessed inside a chamfered
    anodized gunmetal bezel frame for the Scene 2 TPU-Cap peel close-up!
    """
    M = get_hw_mats()
    G = mk_empty(sc, "SlabLink_GoldDetail_Root", (cx, cy, z_top), parent)

    # Recessed gunmetal anodized bezel surround (64 x 16 mm)
    bm_fr = bmesh.new()
    frame_bm(bm_fr, rcham(65.0, 17.5, 2.2), rcham(60.0, 12.6, 1.4), -1.6, 0.08, 'Z')
    mk_obj(sc, "SlabLink_AnodBezel", bm_fr, M["gunmetal"], G)

    # Dark PCB floor inside recess
    bm_fl = bmesh.new()
    box_bm(bm_fl, -30.0, 30.0, -6.3, 6.3, -2.0, -1.35)
    mk_obj(sc, "SlabLink_RecessFloor", bm_fl, M["pcb_blk"], G)

    # Samtec SEARAY 80-pin high-speed USB4 connector (left side) + individual ENIG gold pin rows!
    bm_sr = bmesh.new()
    box_bm(bm_sr, -27.5, 5.5, -4.6, 4.6, -1.35, -0.35)
    mk_obj(sc, "SlabLink_SEARAY_Body", bm_sr, M["searay"], G)

    bm_gd = bmesh.new()
    # 20 x 4 = 80 gleaming ENIG gold contact pins!
    for ix in range(20):
        px = -25.2 + ix * 1.48
        for iy in range(4):
            py = -2.4 + iy * 1.60
            box_bm(bm_gd, px - 0.38, px + 0.38, py - 0.38, py + 0.38, -0.40, -0.05)

    # Samtec mPOWER 48V / 18A high-current blades (right side, >11.7 mm separated!)
    bm_mp = bmesh.new()
    box_bm(bm_mp, 16.5, 27.8, -4.4, 4.4, -1.35, -0.30)
    mk_obj(sc, "SlabLink_mPOWER_Body", bm_mp, M["searay"], G)
    for bx in (19.6, 24.6):
        box_bm(bm_gd, bx - 1.1, bx + 1.1, -3.2, 3.2, -0.35, -0.02)

    mk_obj(sc, "SlabLink_ENIG_Pins", bm_gd, M["gold"], G)
    return G
