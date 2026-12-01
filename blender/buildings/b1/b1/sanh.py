"""Sanh B1 (tang 1) trong hinh quat duoi hoi truong, cung hai khoi ben (lop hoc, thang may, cau thang)
va phong kin phia sau dinh quat. Mat tien (kinh cong, cua vao) la phan F1 cua lobby.py.

Bo cuc theo docs/plans/b1_sanh_tang1.svg. Toa do thiet ke (X, d): X huong dong, d = khoang cach doc truc
tu dinh quat. Tran sanh = mat duoi san hoi truong (cao do 7.7 m).
"""
import math

import bpy
from mathutils import Vector

from .auditorium import Fan
from .config import ENTRANCE_PART, level_top
from .lobby import REC
from .materials import principled
from .meshkit import MB, collection, prism

T = 0.35                # day tuong ngoai
H = level_top(2) - 0.4  # tran sanh (cao do 7.7 m)
D_REC = 4.8             # mieng hom le tan
LINTEL = 3.6            # cao do dam cua hom / loi sang hanh lang
OPEN_S = (11.3, 14.5)   # doan lo sang hanh lang tren tuong ben (do dai tu p0)
WING_LEN = {0: 32.4, 1: 29.2}   # chieu dai khoi ben (m): k=0 canh dong, k=1 canh tay
WING_W, CORR, WH = 12.45, 3.0, 4.5
# (loai, s0, s1) tung gian cua hai khoi, tu phia dinh quat ra
BAYS = {0: [('lift', 0.6, 8.3), ('room', 8.5, 16.2), ('room', 16.4, 24.2), ('room', 24.4, 32.1)],
        1: [('lift', 0.6, 7.5), ('room', 7.7, 14.6), ('room', 14.8, 21.7), ('room', 21.9, 28.9)]}


def make_sanh_materials():
    principled('B1_SanhWall', (0.86, 0.86, 0.84), 0.7)
    principled('B1_SanhJoint', (0.04, 0.04, 0.045), 0.6)
    principled('B1_SanhFloor', (0.12, 0.125, 0.13), 0.12, coat=0.6)
    principled('B1_SanhRed', (0.33, 0.12, 0.09), 0.14, coat=0.6)
    principled('B1_SanhGrey', (0.24, 0.25, 0.26), 0.14, coat=0.6)
    principled('B1_SanhConcrete', (0.90, 0.90, 0.88), 0.65)
    principled('B1_SanhSoffit', (0.20, 0.21, 0.23), 0.5)
    principled('B1_SanhCeiling', (0.84, 0.84, 0.82), 0.9)
    principled('B1_SanhDeskTop', (0.03, 0.03, 0.035), 0.3)
    principled('B1_SanhBand', (0.40, 0.41, 0.43), 0.35, 0.7)
    principled('B1_SanhPlant', (0.05, 0.22, 0.06), 0.8)
    principled('B1_Marble', (0.86, 0.85, 0.82), 0.15, coat=0.5)
    principled('B1_LiftBrown', (0.30, 0.11, 0.07), 0.3)
    principled('B1_TileGrey', (0.46, 0.48, 0.51), 0.25)
    principled('B1_TileCream', (0.78, 0.72, 0.60), 0.25)


class Frame:
    """Toa do thiet ke (X, d) <-> toa do the gioi."""

    def __init__(self, fan):
        self.fan = fan
        self.ax = Vector((math.cos(fan.th0), math.sin(fan.th0)))
        self.rt = Vector((math.sin(fan.th0), -math.cos(fan.th0)))
        self.ya = self.loc(fan.A)[1]
        self.lines = []
        for p0, d in fan.lines:
            x, y = self.loc(p0)
            self.lines.append(((x, y - self.ya), (d.dot(self.rt), d.dot(self.ax))))

    def loc(self, p):
        v = p - self.fan.C
        return v.dot(self.rt), v.dot(self.ax)

    def w(self, x, d):
        return self.fan.C + self.rt * x + self.ax * (self.ya + d)

    def xl(self, k, d):
        (px, pd), (dx, dd) = self.lines[k]
        return px + dx * (d - pd) / dd

    def inside(self, x, d, m, r_max):
        if d < 1.0:
            return False
        lo, hi = sorted((self.xl(0, d), self.xl(1, d)))
        return lo + m * 1.4 < x < hi - m * 1.4 and math.hypot(x, self.ya + d) < r_max - m


def _pts(fr, pts):
    return [fr.w(x, d) for x, d in pts]


def _intersect(p, dp, q, dq):
    den = dp.x * (-dq.y) - dp.y * (-dq.x)
    t = ((q.x - p.x) * (-dq.y) - (q.y - p.y) * (-dq.x)) / den
    return p + dp * t


LIFT_S = (0.6, 2.8)                      # gieng thang may (doc khoi, tinh tu dau giap sanh sau)
LIFT_Q = ((0.6, 2.8), (3.2, 5.4))        # hai buong, tinh tu tuong hanh lang (q0)
CLAD = {2: 'B1_Marble', 3: 'B1_LiftBrown'}
TILE = {2: 'B1_TileGrey', 3: 'B1_TileCream'}
STAIR_U, STAIR_V = (WING_W - 2.9, WING_W - 0.3), (2.0, 8.6)   # cau thang chu U trong sanh sau (sat tuong ngoai)


def floor_zh(lv):
    """Mat san va chieu cao thong thuy tang lv (tran day 0.15 m, mat tren = san tang tren, khop san hoi truong)."""
    z0 = level_top(lv - 1)
    return z0, level_top(lv) - z0 - 0.15


def wing_floor(wing, cores, ceil, fan, k, lv):
    """Mot tang cua khoi ben k (0 dong, 1 tay). Gian dau la thang may, cua quay ra sanh sau."""
    z0, h = floor_zh(lv)
    p0, d = fan.lines[k]
    n_in = (p0 - fan.A).normalized()
    L, O = WING_LEN[k], -n_in
    q3 = lambda s_, q_: p0 + d * s_ + O * (T + q_)
    quad = lambda sa, sb, qa, qb: [q3(sa, qa), q3(sb, qa), q3(sb, qb), q3(sa, qb)]
    zt = z0 + h
    q0, q1 = CORR + 0.2, WING_W - 0.3
    if lv == 1:
        prism(wing, quad(0.3, L - 0.3, 0, WING_W), -0.3, 0.0, 'B1_SanhFloor')
    else:
        prism(wing, quad(0.0, L - 0.3, 0, CORR), z0, z0 + 0.01, TILE[lv])
    prism(wing, quad(0.0, L, WING_W - 0.3, WING_W), z0, zt + 0.15, 'B1_SanhWall')       # tuong ngoai
    prism(wing, quad(L - 0.3, L, 0, WING_W), z0, zt + 0.15, 'B1_SanhWall')              # dau hoi
    # tuong giap sanh sau: dau hanh lang de trong, hai cua thang may
    doors = [q0 + (a + b) / 2 for a, b in LIFT_Q]
    qq = [CORR] + [x for m in doors for x in (m - 0.55, m + 0.55)] + [WING_W]
    for qa, qb in zip(qq[::2], qq[1::2]):
        prism(wing, quad(0.0, 0.3, qa, qb), z0, zt + 0.15, 'B1_SanhWall')
    for m in doors:
        prism(wing, quad(0.0, 0.3, m - 0.55, m + 0.55), z0 + 2.2, zt + 0.15, 'B1_SanhWall')
        prism(cores, quad(0.25, 0.3, m - 0.55, m + 0.55), z0, z0 + 2.2, 'B1_Steel')
    if lv in CLAD:                                                                      # op quanh cua thang may
        qa, qb = q0 + LIFT_Q[0][0] - 0.3, q0 + LIFT_Q[1][1] + 0.3
        cut = [qa] + [x for m in doors for x in (m - 0.55, m + 0.55)] + [qb]
        for c0, c1 in zip(cut[::2], cut[1::2]):
            prism(cores, quad(-0.06, 0.0, c0, c1), z0, z0 + 2.7, CLAD[lv])
        for m in doors:
            prism(cores, quad(-0.06, 0.0, m - 0.55, m + 0.55), z0 + 2.2, z0 + 2.7, CLAD[lv])
    prev = 0.3
    for kind, s0, s1 in BAYS[k]:
        sm = (s0 + s1) / 2
        prism(wing, quad(s1, s1 + 0.2, q0, q1), z0, zt + 0.15, 'B1_SanhWall')              # vach giua cac gian
        prism(ceil, quad(s0, s1, 0, q1 + 0.3), zt, zt + 0.15, 'B1_SanhCeiling')
        if kind == 'room':
            for sa, sb, za, zb in ((prev, sm - 0.65, z0, zt), (sm - 0.65, sm + 0.65, z0 + 2.2, zt)):
                prism(wing, quad(sa, sb, CORR, CORR + 0.2), za, zb, 'B1_SanhWall')
            prev = sm + 0.65
        else:
            prism(wing, quad(prev, s1, CORR, CORR + 0.2), z0, zt, 'B1_SanhWall')
            prev = s1
            for a, b in LIFT_Q:
                prism(cores, quad(LIFT_S[0], LIFT_S[1], q0 + a, q0 + b), z0, zt, 'B1_SanhWall')
    prism(wing, quad(prev, L - 0.3, CORR, CORR + 0.2), z0, zt, 'B1_SanhWall')
    prism(ceil, quad(0.3, L - 0.3, 0, CORR), zt, zt + 0.15, 'B1_SanhCeiling')


def rear_floor(mb, stair, ceil, fan, lv):
    """O vuong sau dinh quat: tang 1 la phong kin (cua sau), tang 2-3 la sanh thang may.
    Cau thang chu U sat tuong ngoai noi cac tang."""
    z0, h = floor_zh(lv)
    zt = z0 + h
    oe, ow = -(fan.lines[0][0] - fan.A).normalized(), -(fan.lines[1][0] - fan.A).normalized()
    sq = lambda u, v: fan.A + oe * u + ow * v
    rect = lambda u0, u1, v0, v1: [sq(u0, v0), sq(u1, v0), sq(u1, v1), sq(u0, v1)]
    (ua, ub), (va, vb) = STAIR_U, STAIR_V
    if lv == 1:
        prism(mb, rect(0, WING_W, 0, WING_W), -0.3, 0.0, 'B1_SanhFloor')
    else:
        for r in (rect(0, ua, 0, WING_W), rect(ua, WING_W, 0, va), rect(ua, WING_W, vb, WING_W)):
            prism(mb, r, z0, z0 + 0.01, TILE[lv])
    if lv < 3:                                                                          # tran chua gieng thang
        for r in (rect(0, ua, 0, WING_W), rect(ua, WING_W, 0, va), rect(ua, WING_W, vb, WING_W)):
            prism(ceil, r, zt, zt + 0.15, 'B1_SanhCeiling')
    else:
        prism(ceil, rect(0, WING_W, 0, WING_W), zt, zt + 0.15, 'B1_SanhCeiling')
    W_ = WING_W
    if lv == 1:                                                                         # cua sau o cuoi ngach
        dv = (W_ - 0.3 + vb) / 2
        for v0, v1 in ((0, dv - 0.9), (dv + 0.9, W_)):
            prism(mb, rect(W_ - 0.3, W_, v0, v1), z0, zt + 0.15, 'B1_SanhWall')
        prism(mb, rect(W_ - 0.3, W_, dv - 0.9, dv + 0.9), z0 + 2.2, zt + 0.15, 'B1_SanhWall')
        prism(mb, rect(W_ - 0.05, W_, dv - 0.9, dv + 0.9), z0, z0 + 2.2, 'B1_Steel')
        prism(mb, rect(0, W_, W_ - 0.3, W_), z0, zt + 0.15, 'B1_SanhWall')
    else:                                                                               # cua so cuoi ngach
        prism(mb, rect(W_ - 0.3, W_, 0, W_), z0, zt + 0.15, 'B1_SanhWall')
        for u0, u1, za, zb in ((0, ua + 0.3, z0, zt + 0.15), (ub - 0.1, W_, z0, zt + 0.15),
                               (ua + 0.3, ub - 0.1, z0, z0 + 0.9), (ua + 0.3, ub - 0.1, z0 + 2.6, zt + 0.15)):
            prism(mb, rect(u0, u1, W_ - 0.3, W_), za, zb, 'B1_SanhWall')
        prism(mb, rect(ua + 0.3, ub - 0.1, W_ - 0.17, W_ - 0.13), z0 + 0.9, z0 + 2.6, 'B1_GlassDark')
    if lv < 3:                                                                          # ve 1 sat tuong, chieu nghi, ve 2 quay ve
        um, n, half = (ua + ub) / 2, 12, (h + 0.15) / 2
        run = vb - 1.2 - va
        for i in range(n):
            v0, v1 = va + run * i / n, va + run * (i + 1) / n
            prism(stair, rect(um + 0.05, ub, v0, v1), z0, z0 + half * (i + 1) / n, 'B1_SanhConcrete')
            w0, w1 = vb - 1.2 - run * (i + 1) / n, vb - 1.2 - run * i / n
            prism(stair, rect(ua, um - 0.05, w0, w1), z0 + half, z0 + half + half * (i + 1) / n, 'B1_SanhConcrete')
        prism(stair, rect(ua, ub, vb - 1.2, vb), z0, z0 + half, 'B1_SanhConcrete')
        prism(stair, rect(um - 0.05, um + 0.05, va, vb - 1.2), z0, z0 + 2 * half + 0.9, 'B1_SanhWall')   # vach giua hai ve


def build_classrooms(parent, info):
    """Tang 2, 3: sanh thang may o o vuong sau dinh quat (hinh quat la thong tang sanh tang 1),
    hai khoi ben voi hanh lang va lop hoc. Bo cuc theo docs/plans/b1_tang2.svg."""
    fan = Fan(info[ENTRANCE_PART]['pts'])
    fr = Frame(fan)
    coll = collection(parent, 'B1_LopHoc')
    oe, ow = -(fan.lines[0][0] - fan.A).normalized(), -(fan.lines[1][0] - fan.A).normalized()
    sq = lambda u, v: fan.A + oe * u + ow * v
    for lv in (2, 3):
        z0, h = floor_zh(lv)
        wing, cores, ceil = MB(f'B1_LopHoc{lv}_Wings'), MB(f'B1_LopHoc{lv}_Cores'), MB(f'B1_LopHoc{lv}_Ceiling')
        for k in (0, 1):
            wing_floor(wing, cores, ceil, fan, k, lv)
        rear_floor(wing, cores, ceil, fan, lv)
        ld = bpy.data.lights.new(f'B1_LopHoc{lv}_LightSanh', 'AREA')
        ld.energy, ld.shape, ld.size = 400, 'SQUARE', 4
        lo_ = bpy.data.objects.new(ld.name, ld)
        lo_.location = (sq(5.5, 5.5).x, sq(5.5, 5.5).y, z0 + h - 0.3)
        coll.objects.link(lo_)
        for mb in (wing, cores, ceil):
            mb.build(coll)
        for k in (0, 1):
            p0, d = fan.lines[k]
            n_in = (p0 - fan.A).normalized()
            for s_ in (6.0, 14.0, 22.0):
                p = p0 + d * s_ - n_in * (T + 1.5)
                ld = bpy.data.lights.new(f'B1_LopHoc{lv}_Light{k}_{int(s_)}', 'AREA')
                ld.energy, ld.shape, ld.size = 120, 'SQUARE', 2
                lo_ = bpy.data.objects.new(ld.name, ld)
                lo_.location = (p.x, p.y, z0 + h - 0.3)
                coll.objects.link(lo_)

        cd = bpy.data.cameras.new(f'Cam_LopHoc{lv}Plan')
        cd.lens = 30
        ob = bpy.data.objects.new(cd.name, cd)
        p = fr.w(0.0, 4.0)
        ob.location = (p.x, p.y, 62.0)
        ob.rotation_euler = (Vector((p.x, p.y, 0.0)) - ob.location).to_track_quat('-Z', 'Y').to_euler()
        coll.objects.link(ob)
    p_c, d_c = fan.lines[0]
    n_c = (p_c - fan.A).normalized()
    a_, b_ = p_c + d_c * 2.0 - n_c * (T + 1.5), p_c + d_c * 26.0 - n_c * (T + 1.5)
    z = level_top(1) + 0.15 + 1.6
    cd = bpy.data.cameras.new('Cam_LopHoc2Wing')
    cd.lens = 17
    cw = bpy.data.objects.new(cd.name, cd)
    cw.location = (a_.x, a_.y, z)
    cw.rotation_euler = (Vector((b_.x, b_.y, z + 0.1)) - cw.location).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(cw)
    z = floor_zh(2)[0] + 1.6
    cd = bpy.data.cameras.new('Cam_LopHoc2Sanh')
    cd.lens = 16
    cs = bpy.data.objects.new(cd.name, cd)
    p, t = sq(7.0, 8.5), sq(3.5, 0.0)
    cs.location = (p.x, p.y, z)
    cs.rotation_euler = (Vector((t.x, t.y, z)) - cs.location).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(cs)
    z = floor_zh(3)[0] + 1.6                                      # hanh lang tang 3, nhin cua vao hoi truong
    p_c, d_c = fan.lines[0]
    n_c = (p_c - fan.A).normalized()
    door = fan.edge_pt(0, fan.R_CUT + 1.55)
    p, t = door + d_c * 5.0 - n_c * (T + 2.4), door - n_c * T
    cd = bpy.data.cameras.new('Cam_LopHoc3Door')
    cd.lens = 18
    cs = bpy.data.objects.new(cd.name, cd)
    cs.location = (p.x, p.y, z)
    cs.rotation_euler = (Vector((t.x, t.y, z - 0.3)) - cs.location).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(cs)
    return coll


def build_sanh(parent, info):
    make_sanh_materials()
    fan = Fan(info[ENTRANCE_PART]['pts'])
    fr = Frame(fan)
    coll = collection(parent, 'B1_Sanh')
    th0, R, RI = fan.th0, fan.R, fan.R_IN
    R_GL = R + REC - 0.1            # mat kinh tang tret (lobby.py: lui vao 2.2 m sau duong cung)

    (e0, de), (w0, dw) = fan.lines
    ai = _intersect(e0, de, w0, dw)
    lo, hi = fan.span(RI)
    inner = [ai] + fan.arc(RI, lo, hi)

    # --- san, tran ---
    floor = MB('B1_SanhFloor')
    prism(floor, inner, -0.3, 0.0, 'B1_SanhFloor')
    floor.build(coll)
    ceil = MB('B1_SanhCeiling')
    prism(ceil, inner, H, H + 0.06, 'B1_SanhCeiling')
    ceil.build(coll)

    pat = MB('B1_SanhFloorPattern')
    step = 1.75
    for i in range(-4, 12):
        for j in range(-4, 12):
            cx, cd = (i - j) * step, 6.5 + (i + j) * step
            half = step * 0.78
            corners = [(cx - half, cd), (cx, cd + half), (cx + half, cd), (cx, cd - half)]
            if not all(fr.inside(x, d, 0.45, R_GL) for x, d in corners):
                continue
            mat = 'B1_SanhRed' if (i + j) % 3 == 0 else ('B1_SanhGrey' if (i + j) % 3 == 1 else None)
            if mat:
                prism(pat, _pts(fr, corners), 0.0, 0.012, mat, bottom=False)
    pat.build(coll)

    # --- tuong ben + khoi ben (hanh lang, lop hoc, thang may, cau thang) ---
    walls, joints, wing = MB('B1_SanhWalls'), MB('B1_SanhJoints'), MB('B1_SanhWings')
    cores, wceil = MB('B1_SanhCores'), MB('B1_SanhWingCeiling')
    for k in (0, 1):
        p0, d = fan.lines[k]
        n_in = (p0 - fan.A).normalized()
        t_ai = (ai - p0).dot(d)
        s_end = (fan.edge_pt(k, RI) - p0).dot(d)
        pt = lambda s: p0 + d * s
        seg = lambda sa, sb, z0, z1: prism(walls, [pt(sa), pt(sb), pt(sb) - n_in * T, pt(sa) - n_in * T], z0, z1, 'B1_SanhWall')
        seg(t_ai, OPEN_S[0], 0, H)
        seg(OPEN_S[1], s_end, 0, H)
        seg(OPEN_S[0], OPEN_S[1], LINTEL, H)
        s = t_ai + 0.9
        while s < s_end - 0.3:
            if not (OPEN_S[0] - 0.05 < s < OPEN_S[1] + 0.05):
                prism(joints, [pt(s), pt(s + 0.025), pt(s + 0.025) + n_in * 0.012, pt(s) + n_in * 0.012], 0.0, H, 'B1_SanhJoint')
            s += 1.25
        for sa, sb in ((t_ai, OPEN_S[0]), (OPEN_S[1], s_end)):
            prism(joints, [pt(sa), pt(sb), pt(sb) + n_in * 0.012, pt(sa) + n_in * 0.012], 4.4, 4.425, 'B1_SanhJoint')

        wing_floor(wing, cores, wceil, fan, k, 1)
    walls.build(coll)
    joints.build(coll)
    wing.build(coll)
    cores.build(coll)

    # --- phong kin phia sau dinh quat: thang may quay cua vao, cau thang chu U len tang 2, cua sau ---
    rear = MB('B1_SanhRearRoom')
    rear_floor(rear, rear, wceil, fan, 1)
    rear.build(coll)
    c_r = fan.A - ((fan.lines[0][0] - fan.A).normalized() + (fan.lines[1][0] - fan.A).normalized()) * 5.5
    ld = bpy.data.lights.new('B1_SanhRearLight', 'AREA')
    ld.energy, ld.shape, ld.size = 400, 'SQUARE', 4
    lo_ = bpy.data.objects.new(ld.name, ld)
    lo_.location = (c_r.x, c_r.y, floor_zh(1)[1] - 0.3)
    coll.objects.link(lo_)
    wceil.build(coll)

    # --- hom le tan phia dinh quat: dam cua hom, hai khoi tuong, quay chu V ---
    rec = MB('B1_SanhReception')
    xe = lambda d_: max(fr.xl(0, d_), fr.xl(1, d_))
    xw = lambda d_: min(fr.xl(0, d_), fr.xl(1, d_))
    kw, ke = xw(D_REC), xe(D_REC)
    prism(rec, _pts(fr, [(kw, D_REC - 0.15), (ke, D_REC - 0.15), (ke, D_REC + 0.2), (kw, D_REC + 0.2)]), LINTEL, H, 'B1_SanhWall')
    for sx in (-1, 1):
        edge = kw if sx < 0 else ke
        inner_x = edge + sx * 1.5
        far_x = xw(D_REC + 1.2) if sx < 0 else xe(D_REC + 1.2)
        prism(rec, _pts(fr, [(edge, D_REC), (inner_x, D_REC), (inner_x, D_REC + 1.2), (far_x, D_REC + 1.2)]), 0.0, H, 'B1_SanhWall')
    prism(rec, [ai, fr.w(ke, D_REC), fr.w(kw, D_REC)], LINTEL - 0.06, LINTEL, 'B1_SanhSoffit')
    # tuong logo HUST sau quay
    prism(rec, _pts(fr, [(xw(1.7) + 0.05, 1.65), (xe(1.7) - 0.05, 1.65), (xe(1.7) - 0.05, 1.75), (xw(1.7) + 0.05, 1.75)]), 0.0, LINTEL - 0.06, 'B1_SanhWall')
    prism(rec, _pts(fr, [(-0.6, 1.6), (1.0, 1.6), (1.0, 1.65), (-0.6, 1.65)]), 1.7, 2.5, 'B1_SanhBand')
    # quay le tan chu V: hai canh song song hai canh thang cua quat, mui chu V huong ve dinh
    off0, off1 = 1.6, 2.4
    lines = []
    for k in (0, 1):
        p0, d = fan.lines[k]
        n_in = (p0 - fan.A).normalized()
        lines.append((p0 + n_in * off0, p0 + n_in * off1, d))
    tip0 = _intersect(lines[0][0], lines[0][2], lines[1][0], lines[1][2])
    tip1 = _intersect(lines[0][1], lines[0][2], lines[1][1], lines[1][2])
    s_arm = 3.1
    arm = lambda k, which, tip: tip + lines[k][2] * s_arm
    desk = [tip0, arm(0, 0, tip0), arm(0, 1, tip1), tip1, arm(1, 1, tip1), arm(1, 0, tip0)]
    prism(rec, desk, 0.0, 1.05, 'B1_SanhConcrete')
    prism(rec, desk, 1.05, 1.1, 'B1_SanhDeskTop')
    rec.build(coll)

    # --- ghe be tong chu V sat tuong kinh, phia tay cua vao ---
    xe_end, xw_end = fr.loc(fan.E_e)[0], fr.loc(fan.E_w)[0]
    ent_x = xw_end + 0.56 * (xe_end - xw_end)
    ent_rel = -math.asin(ent_x / RI)
    hg, pier = 1.9 / RI, 1.5 / RI

    def band(r0, r1, a0_, a1_):
        return fan.arc(r1, a0_, a1_, 0.3) + fan.arc(r0, a1_, a0_, 0.3)

    bench = MB('B1_SanhBench')
    b0 = ent_rel + hg + pier + 0.05
    b1 = b0 + 0.66
    bm = (b0 + b1) / 2
    for a0_, a1_ in ((b0, bm), (bm + 0.02, b1)):
        prism(bench, band(R_GL - 1.5, R_GL - 0.5, a0_, a1_), 0.0, 0.45, 'B1_SanhConcrete')
    bench.build(coll)

    plants = MB('B1_SanhPlants')
    for ang, r in ((ent_rel - hg - pier - 0.12, R_GL - 0.8), (ent_rel - hg - pier - 0.2, R_GL - 1.6)):
        c = fan.pol(r, th0 + ang)
        for a in range(0, 360, 45):
            tip = c + Vector((math.cos(math.radians(a)), math.sin(math.radians(a)))) * 0.55
            prism(plants, [c + Vector((0.04, 0)), c + Vector((0, 0.04)), tip], 0.9, 1.0, 'B1_SanhPlant')
        prism(plants, [c + Vector((0.3, 0)), c + Vector((0, 0.3)), c + Vector((-0.3, 0)), c + Vector((0, -0.3))], 0.0, 0.6, 'B1_SanhConcrete')
    plants.build(coll)

    # --- den, camera ---
    for i, (x, d_) in enumerate(((0.0, 6.5), (0.0, 11.0), (-1.0, 3.2))):
        p = fr.w(x, d_)
        ld = bpy.data.lights.new(f'B1_SanhLight{i}', 'AREA')
        ld.energy, ld.shape, ld.size = 700, 'SQUARE', 5
        lo_ = bpy.data.objects.new(f'B1_SanhLight{i}', ld)
        lo_.location = (p.x, p.y, H - 0.4 if i < 2 else LINTEL - 0.4)
        coll.objects.link(lo_)
    for k in (0, 1):                                    # den hanh lang hai khoi
        p0, d = fan.lines[k]
        n_in = (p0 - fan.A).normalized()
        for s_ in (6.0, 14.0, 22.0):
            p = p0 + d * s_ - n_in * (T + 1.5)
            ld = bpy.data.lights.new(f'B1_SanhWingLight{k}_{int(s_)}', 'AREA')
            ld.energy, ld.shape, ld.size = 120, 'SQUARE', 2
            lo_ = bpy.data.objects.new(ld.name, ld)
            lo_.location = (p.x, p.y, WH - 0.3)
            coll.objects.link(lo_)

    def cam(name, x, d_, z, tx, td, tz, lens):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        ob = bpy.data.objects.new(name, cd)
        p, t = fr.w(x, d_), fr.w(tx, td)
        ob.location = (p.x, p.y, z)
        ob.rotation_euler = (Vector((t.x, t.y, tz)) - ob.location).to_track_quat('-Z', 'Y').to_euler()
        coll.objects.link(ob)

    cam('Cam_SanhEntry', ent_x, 12.0, 1.6, -0.8, 3.0, 1.2, 17)
    cam('Cam_SanhGlass', 0.5, 7.0, 1.6, -8.0, 12.0, 2.6, 17)
    p_c, d_c = fan.lines[0]
    n_c = (p_c - fan.A).normalized()
    a_, b_ = p_c + d_c * 2.0 - n_c * (T + 1.5), p_c + d_c * 26.0 - n_c * (T + 1.5)
    cd = bpy.data.cameras.new('Cam_SanhWing')
    cd.lens = 17
    cw = bpy.data.objects.new('Cam_SanhWing', cd)
    cw.location = (a_.x, a_.y, 1.6)
    cw.rotation_euler = (Vector((b_.x, b_.y, 1.7)) - cw.location).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(cw)
    cam('Cam_SanhPlan', 0.0, 4.0, 62.0, 0.0, 4.0, 0.0, 30)
    oe, ow = -(fan.lines[0][0] - fan.A).normalized(), -(fan.lines[1][0] - fan.A).normalized()
    p, t = fan.A + oe * 7.0 + ow * 8.5, fan.A + oe * 3.5
    cd = bpy.data.cameras.new('Cam_SanhRear')
    cd.lens = 16
    cr = bpy.data.objects.new(cd.name, cd)
    cr.location = (p.x, p.y, 1.6)
    cr.rotation_euler = (Vector((t.x, t.y, 1.6)) - cr.location).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(cr)
    return coll
