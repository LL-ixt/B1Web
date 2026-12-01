"""Ve so do mat bang tang 2 B1 (ban nhap de user sua), cung khung va huong voi plan_lobby.py.

Chay tu thu muc goc repo:
    blender -b -P blender/tools/plan_tang2.py
Ra: docs/plans/b1_tang2.svg
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'buildings', 'b1'))

from b1.auditorium import Fan  # noqa: E402
from b1.config import B1_WAY, ENTRANCE_PART  # noqa: E402
from b1.osm import load_osm, make_projector  # noqa: E402
from b1.wings import load_parts  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'docs', 'plans', 'b1_tang2.svg')
S, W_T, W = 21.5, 0.35, 1500
WB, CORR = 12.45, 3.0
LB = {'E': 32.4, 'W': 29.2}
BAYS = {
    'E': [('lift', 0.6, 8.3, 'Thang máy 1–2'), ('room', 8.5, 16.2, 'Phòng 202'),
          ('room', 16.4, 24.2, 'Phòng 203'), ('room', 24.4, 32.1, 'Phòng 204')],
    'W': [('lift', 0.6, 7.5, 'Thang máy 3–4'), ('room', 7.7, 14.6, 'Phòng 206'),
          ('room', 14.8, 21.7, 'Phòng 207'), ('room', 21.9, 28.9, 'Phòng 208')],
}

osm = load_osm(os.path.join(os.path.dirname(HERE), 'data', 'map.osm'))
fan = Fan(load_parts(osm, make_projector(osm[0], osm[1][B1_WAY]['refs'][:-1]))[ENTRANCE_PART]['pts'])
ax = (math.cos(fan.th0), math.sin(fan.th0))
rt = (math.sin(fan.th0), -math.cos(fan.th0))


def loc(p):
    d = p - fan.C
    return (d.x * rt[0] + d.y * rt[1], d.x * ax[0] + d.y * ax[1])


def norm(v):
    l_ = math.hypot(*v)
    return (v[0] / l_, v[1] / l_)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


A, E, Wp = loc(fan.A), loc(fan.E_e), loc(fan.E_w)
R = fan.R
RI, YA = R - W_T, A[1]
dE, dW = norm(sub(E, A)), norm(sub(Wp, A))
nE, nW = (-dE[1], dE[0]), (-dW[1], dW[0])
nE = nE if nE[0] * dW[0] + nE[1] * dW[1] > 0 else (-nE[0], -nE[1])    # phap tuyen vao trong quat
nW = nW if nW[0] * dE[0] + nW[1] * dE[1] > 0 else (-nW[0], -nW[1])
oE, oW = (-nE[0], -nE[1]), (-nW[0], -nW[1])
DIRS = {'E': (dE, oE, nE), 'W': (dW, oW, nW)}
ang = lambda p: math.atan2(p[1], p[0])


def arc_pts(r, a0, a1, step=0.25):
    n = max(2, int(abs(a1 - a0) * r / step))
    return [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def bp(k, s_, q):
    d_, o_, _ = DIRS[k]
    return (A[0] + d_[0] * s_ + o_[0] * q, A[1] + d_[1] * s_ + o_[1] * q)


def line_circle(p0, d, r):
    b = d[0] * p0[0] + d[1] * p0[1]
    c = p0[0] ** 2 + p0[1] ** 2 - r * r
    return add(p0, d, -b + math.sqrt(b * b - c))


E0, W0 = add(A, nE, W_T), add(A, nW, W_T)
den = dE[0] * (-dW[1]) - dE[1] * (-dW[0])
AI = add(E0, dE, ((W0[0] - E0[0]) * (-dW[1]) - (W0[1] - E0[1]) * (-dW[0])) / den)
E_in, W_in = line_circle(E0, dE, RI), line_circle(W0, dW, RI)
outer = [A, E] + arc_pts(R, ang(E), ang(Wp))[1:-1] + [Wp]
inner = [AI, E_in] + arc_pts(RI, ang(E_in), ang(W_in))[1:-1] + [W_in]
REAR = [A, add(A, oE, WB), add(add(A, oE, WB), oW, WB), add(A, oW, WB)]

_all = outer + REAR + [bp(k, s_, q) for k in 'EW' for s_, q in ((0, 0), (LB[k], 0), (LB[k], WB), (0, WB))]
_xmin, _xmax = min(p[0] for p in _all), max(p[0] for p in _all)
_dmin, _dmax = min(p[1] for p in _all) - YA, max(p[1] for p in _all) - YA
OX, OY = 750.0 + (_xmin + _xmax) / 2 * S, 150.0 - _dmin * S
YB = OY + max(_dmax, 22.0) * S + 30
H = int(YB + 260)
X = lambda x, y: OX - x * S          # xoay 180 do: mat tien o duoi, dong ben trai (giong so do tang 1)
Y = lambda x, y: OY + (y - YA) * S
NAVY, TILE, BLUE, GREY, ROOM = '#1f2d44', '#e3e7ec', '#7db8ea', '#d9dce2', '#d6e8f7'
svg = []


def P(pts):
    return ' '.join(f'{X(*p):.1f},{Y(*p):.1f}' for p in pts)


def poly(pts, fill, stroke='none', sw=1, extra=''):
    svg.append(f'<polygon points="{P(pts)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')


def line(a, b, stroke=NAVY, sw=2, dash=''):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    svg.append(f'<line x1="{X(*a):.1f}" y1="{Y(*a):.1f}" x2="{X(*b):.1f}" y2="{Y(*b):.1f}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def text(x, y, s, size=15, bold=False, fill='#111', rot=0, px=False):
    xx, yy = (x, y) if px else (X(x, y), Y(x, y))
    w = ' font-weight="700"' if bold else ''
    r = f' transform="rotate({rot} {xx:.1f} {yy:.1f})"' if rot else ''
    svg.append(f'<text x="{xx:.1f}" y="{yy:.1f}" font-size="{size}" text-anchor="middle" fill="{fill}"{w}{r}>{s}</text>')


def box(k, s0, s1, q0, q1, fill, stroke=NAVY, sw=1.5):
    poly([bp(k, s0, q0), bp(k, s1, q0), bp(k, s1, q1), bp(k, s0, q1)], fill, stroke, sw)


svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="Segoe UI, Arial, sans-serif">')
svg.append(f'<rect width="{W}" height="{H}" fill="#fbfbfc"/>')
for g in range(0, max(W, H), 36):
    svg.append(f'<line x1="{g}" y1="0" x2="{g}" y2="{H}" stroke="#eef0f3"/><line x1="0" y1="{g}" x2="{W}" y2="{g}" stroke="#eef0f3"/>')

# ---- sanh tang 2: o vuong phia sau dinh quat (cho dung chup 360) ----
poly(REAR, NAVY)
poly([add(A, sub(r_, A), 0.97) for r_ in REAR], TILE)
_c = (sum(p[0] for p in REAR) / 4, sum(p[1] for p in REAR) / 4)
_t = add(add(A, oE, 6.6), oW, 7.6)
text(_t[0], _t[1], 'Sảnh tầng 2', 20, True)
text(_t[0], _t[1] + 0.8, 'sàn gạch xám, trần ô lưới', 12, fill='#51607a')
_m = add(add(A, oE, 5.0), oW, 5.0)
cx_, cy_ = X(*_m), Y(*_m)
svg.append(f'<circle cx="{cx_:.1f}" cy="{cy_:.1f}" r="9" fill="#b0413e"/>')
svg.append(f'<circle cx="{cx_:.1f}" cy="{cy_:.1f}" r="20" fill="none" stroke="#b0413e" stroke-width="1.5" stroke-dasharray="4 3"/>')
text(cx_, cy_ + 38, 'Chỗ đứng chụp 360°', 13, True, '#b0413e', px=True)

# cau thang + ngach hanh lang ngan ra cua so (anh 1, 2) – vi tri doan, sat tuong ngoai
sq = lambda u, v: add(add(A, oE, u), oW, v)
sqbox = lambda u0, u1, v0, v1, fill, stroke=NAVY, sw=1.5: poly([sq(u0, v0), sq(u1, v0), sq(u1, v1), sq(u0, v1)], fill, stroke, sw)
u0_, u1_ = WB - 2.9, WB - 0.3
sqbox(u0_, u1_, 2.0, 8.6, '#f4f5f7')
for v0, v1 in ((2.0, 5.2), (5.4, 8.6)):
    for j in range(1, 11):
        v_ = v0 + (v1 - v0) * j / 11
        line(sq(u0_, v_) if v0 < 5 else sq((u0_ + u1_) / 2, v_), sq((u0_ + u1_) / 2, v_) if v0 < 5 else sq(u1_, v_), '#9aa3b3', 1)
line(sq((u0_ + u1_) / 2, 2.0), sq((u0_ + u1_) / 2, 8.6), NAVY, 2)
text(*sq(WB + 1.4, 5.3), 'Cầu thang ?', 13, True, '#b0413e')
sqbox(u0_, u1_, 8.8, WB - 0.3, TILE, 'none')
line(sq(u0_ + 0.2, WB - 0.15), sq(u1_ - 0.2, WB - 0.15), BLUE, 5)
text(*sq(WB + 1.4, 10.6), 'ngách ra cửa sổ ?', 12, fill='#b0413e')
for vv in (4.5, 7.5):                                             # 2 cua trang (anh 3) – vi tri doan
    line(sq(WB - 0.15, vv - 0.6), sq(WB - 0.15, vv + 0.6), '#ffffff', 5) if False else None

# ---- hai khoi ben ----
for k in 'EW':
    L_ = LB[k]
    d_ = DIRS[k][0]
    rot = math.degrees(math.atan2(d_[1], -d_[0]))
    rot = rot - 180 if rot > 90 else (rot + 180 if rot < -90 else rot)
    box(k, 0, L_, 0, WB, NAVY, 'none')
    box(k, 0.3, L_ - 0.3, 0, WB - 0.3, TILE, 'none')
    q0, q1 = CORR + 0.2, WB - 0.3
    box(k, -0.05, 0.35, 0, CORR, TILE, 'none')                       # dau hanh lang mo ra sanh sau
    line(bp(k, 0.15, 0), bp(k, 0.15, CORR), '#b0413e', 1.5, '6 5')
    for kind, s0, s1, lab in BAYS[k]:
        sm = (s0 + s1) / 2
        if kind == 'room':
            box(k, s0, s1, q0, q1, ROOM)
            box(k, s0 - 0.2, s1 + 0.2, CORR, q0, NAVY, 'none')
            box(k, sm - 0.65, sm + 0.65, CORR - 0.02, q0 + 0.02, TILE, 'none')
            line(bp(k, sm - 0.65, CORR + 0.1), bp(k, sm - 0.45, CORR + 1.1), '#3a78c2', 2)
            text(*bp(k, sm, (q0 + q1) / 2), lab, 14, True, rot=rot)
        elif kind == 'lift' and s0 < 1:                              # cua thang may quay ra sanh sau
            box(k, s0, s1, q0, q1, GREY)
            for b0, b1 in ((q0 + 0.6, q0 + 2.8), (q0 + 3.2, q0 + 5.4)):
                box(k, 0.6, 2.8, b0, b1, '#c9cdd5', '#8b93a3', 1.2)
                line(bp(k, 0.6, b0), bp(k, 2.8, b1), '#8b93a3', 1)
                line(bp(k, 0.6, b1), bp(k, 2.8, b0), '#8b93a3', 1)
                box(k, 0.3, 0.55, b0 + 0.55, b1 - 0.55, '#b9a974', 'none')
            box(k, -0.05, 0.35, q0 + 0.6, q0 + 5.4, '#b9a974', 'none')
            text(*bp(k, 5.15, q0 + 2.6), lab, 12, True, rot=rot)
            text(*bp(k, 5.15, q0 + 3.4), 'cửa quay ra sảnh', 11, fill='#6a768d', rot=rot)
        elif kind == 'lift':
            box(k, s0, s1, q0, q1, GREY)
            for a1, a2 in ((s0 + 0.2, sm - 0.1), (sm + 0.1, s1 - 0.2)):
                box(k, a1, a2, q0 + 0.1, q0 + 2.3, '#c9cdd5', '#8b93a3', 1.2)
                line(bp(k, a1, q0 + 0.1), bp(k, a2, q0 + 2.3), '#8b93a3', 1)
                line(bp(k, a1, q0 + 2.3), bp(k, a2, q0 + 0.1), '#8b93a3', 1)
                mid = (a1 + a2) / 2
                box(k, mid - 0.55, mid + 0.55, CORR - 0.25, CORR, '#b9a974', 'none')   # op da quanh cua
            text(*bp(k, sm, 8.4), lab, 14, True, rot=rot)
            text(*bp(k, sm, 9.2), 'ốp đá, cửa ra hành lang', 12, fill='#6a768d', rot=rot)
        else:
            box(k, s0, s1, q0, q1, '#f4f5f7')
            ql = q0 + 3.6

            def flight(sa, sb, qa, qb, along_q):
                box(k, sa, sb, qa, qb, '#fafafa', '#8b93a3', 1.2)
                for j in range(1, 13):
                    t_ = j / 13
                    if along_q:
                        line(bp(k, sa, qa + (qb - qa) * t_), bp(k, sb, qa + (qb - qa) * t_), '#9aa3b3', 1)
                    else:
                        line(bp(k, sa + (sb - sa) * t_, qa), bp(k, sa + (sb - sa) * t_, qb), '#9aa3b3', 1)
            flight(sm - 1.0, sm + 1.0, q0 + 0.6, ql, True)
            box(k, sm - 1.0, sm + 1.0, ql, ql + 1.6, '#eceef2', '#8b93a3', 1.2)
            flight(sm - 3.2, sm - 1.0, ql, ql + 1.6, False)
            flight(sm + 1.0, sm + 3.2, ql, ql + 1.6, False)
            text(*bp(k, sm, 10.0), lab, 14, True, rot=rot)
            text(*bp(k, sm, 10.8), 'mở ra sảnh tầng 2', 12, fill='#6a768d', rot=rot)
    last = BAYS[k][-1][2]
    box(k, last + 0.2, L_ - 0.3, CORR, CORR + 0.2, NAVY, 'none')
    text(*bp(k, L_ - 3.5, CORR / 2 + 0.05), 'Hành lang', 12, fill='#7a6a3a', rot=rot)
text(*bp('E', LB['E'] * 0.5, WB + 2.4), 'Khối cánh Đông', 14, True, '#36445e')
text(*bp('W', LB['W'] * 0.5, WB + 2.4), 'Khối cánh Tây', 14, True, '#36445e')

# ---- hinh quat: sanh tang 1 cao thong 2 tang, tang 2 khong di qua duoc ----
poly(outer, NAVY)
svg.append('<defs><pattern id="void" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           '<rect width="14" height="14" fill="#f7f8fa"/><line x1="0" y1="0" x2="0" y2="14" stroke="#cfd5de" stroke-width="2"/></pattern></defs>')
poly(inner, 'url(#void)')
for a0, a1 in ((ang(E_in) + 0.05, ang(W_in) - 0.05),):            # cua so vanh tang 2
    pts = arc_pts(R - W_T / 2, a0, a1, 0.2)
    svg.append(f'<path d="M ' + ' L '.join(f'{X(*p):.1f},{Y(*p):.1f}' for p in pts) +
               f'" fill="none" stroke="{BLUE}" stroke-width="5" stroke-dasharray="{2.6 * S:.0f} {0.6 * S:.0f}"/>')
text(0.6, YA + 9.0, 'Thông tầng', 22, True, '#51607a')
text(0.6, YA + 10.0, 'sảnh tầng 1 cao hết tầng 2 – không đi qua được', 13, fill='#51607a')
text(0.6, YA + 10.8, 'phía trên là hội trường (tầng 3–4)', 13, fill='#51607a')

# ---- khung thong tin, la ban, thuoc ----
svg.append('<rect x="20" y="24" width="560" height="58" rx="8" fill="#1f2d44"/>')
svg.append('<text x="40" y="62" font-size="28" font-weight="700" fill="#fff">Sơ đồ mặt bằng – Tầng 2 (nháp)</text>')
svg.append('<rect x="20" y="96" width="140" height="38" rx="6" fill="#e4e8ef"/>')
svg.append('<text x="90" y="122" font-size="19" font-weight="700" text-anchor="middle" fill="#2b3547">Tòa nhà B1</text>')
cx, cy = 1370, 80
svg.append(f'<circle cx="{cx}" cy="{cy}" r="40" fill="none" stroke="#1f2d44" stroke-width="2"/>'
           f'<polygon points="{cx - 9},{cy} {cx + 9},{cy} {cx},{cy + 40}" fill="#1f2d44"/>'
           f'<polygon points="{cx - 9},{cy} {cx + 9},{cy} {cx},{cy - 40}" fill="#9fb0c9"/>')
for lab, dx, dy in (('N', 0, 66), ('S', 0, -52), ('E', -58, 6), ('W', 58, 6)):
    svg.append(f'<text x="{cx + dx}" y="{cy + dy}" font-size="19" text-anchor="middle" fill="#1f2d44" font-weight="700">{lab}</text>')
sx0, sy0 = 1230, 190
svg.append(f'<line x1="{sx0}" y1="{sy0}" x2="{sx0 + 10 * S}" y2="{sy0}" stroke="#1f2d44" stroke-width="2"/>')
for m in range(0, 11, 2):
    svg.append(f'<line x1="{sx0 + m * S}" y1="{sy0 - 7}" x2="{sx0 + m * S}" y2="{sy0 + 7}" stroke="#1f2d44" stroke-width="2"/>'
               f'<text x="{sx0 + m * S}" y="{sy0 - 14}" font-size="14" text-anchor="middle">{m}</text>')

svg.append(f'<rect x="20" y="{YB}" width="760" height="230" rx="8" fill="#f3f5f9" stroke="#d5dbe6"/>')
svg.append(f'<text x="40" y="{YB + 32}" font-size="19" font-weight="700" fill="#1f2d44">Giả định (Anh sửa giúp chỗ sai)</text>')
for i, s in enumerate(('1. Sảnh tầng 2 là ô vuông sau đỉnh quạt; hình quạt là thông tầng của sảnh tầng 1.',
                       '2. Hai cụm thang máy (ốp đá) đối xứng, quay cửa ra sảnh, ngay cạnh miệng hành lang.',
                       '3. Cầu thang + ngách ra cửa sổ (ảnh 1, 2): đoán sát tường ngoài – cần sửa.',
                       '4. Hành lang chạy sát thông tầng; lớp học xếp một bên, phía ngoài.',
                       '5. Số phòng tạm: 202–204 (Đông), 206–208 (Tây), cùng vị trí tầng 1.',
                       '6. Tường xa của sảnh có 2 cửa trắng (ảnh 3) – chưa rõ vị trí, chưa vẽ.')):
    svg.append(f'<text x="40" y="{YB + 64 + i * 26}" font-size="14" fill="#222">{s}</text>')
svg.append(f'<rect x="800" y="{YB}" width="680" height="230" rx="8" fill="#f3f5f9" stroke="#d5dbe6"/>')
svg.append(f'<text x="820" y="{YB + 32}" font-size="19" font-weight="700" fill="#1f2d44">Chú giải</text>')
items = (('<rect x="0" y="-6" width="46" height="9" fill="#1f2d44"/>', 'Tường'),
         (f'<rect x="0" y="-8" width="46" height="14" fill="{TILE}" stroke="#9aa3b3"/>', 'Sảnh, hành lang (gạch xám)'),
         (f'<rect x="0" y="-8" width="46" height="14" fill="{ROOM}" stroke="#1f2d44"/>', 'Phòng học'),
         (f'<rect x="0" y="-8" width="46" height="14" fill="{GREY}" stroke="#1f2d44"/>', 'Thang máy'),
         ('<line x1="0" y1="0" x2="46" y2="0" stroke="#b0413e" stroke-width="1.5" stroke-dasharray="6 5"/>', 'Không có tường (mở ra sảnh)'),
         (f'<rect x="0" y="-5" width="46" height="5" fill="{BLUE}"/>', 'Cửa sổ vành cong'),
         ('<rect x="0" y="-6" width="46" height="9" fill="#b9a974"/>', 'Ốp đá quanh cửa thang máy'))
for i, (g, lab) in enumerate(items):
    gx, gy = (820 if i < 4 else 1140), YB + 68 + (i % 4) * 34
    svg.append(f'<g transform="translate({gx},{gy})">{g}</g><text x="{gx + 58}" y="{gy + 5}" font-size="14" fill="#222">{lab}</text>')

svg.append('</svg>')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write('\n'.join(svg))
print('wrote', OUT)
