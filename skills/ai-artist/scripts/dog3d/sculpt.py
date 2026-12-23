# Step 1: the body as a blend of ellipsoids and tapered limbs (a distance field), turned into a dense mesh.
# uv run --with numpy --with scikit-image --with scipy python sculpt.py out.npz
import sys, numpy as np
from skimage.measure import marching_cubes
from scipy import ndimage
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shape import C, K, OFF, MUZ
H = .0017; LO = np.array([-.135, -.60, -.012]); HI = np.array([.135, .56, .735])
N = np.ceil((HI - LO) / H).astype(int); F = np.full(N, .2, np.float32)
ax = [LO[i] + H * np.arange(N[i], dtype=np.float32) for i in range(3)]
def box(lo, hi, pad=.045):
    a = np.maximum(((np.array(lo) - pad - LO) / H).astype(int), 0); b = np.minimum(((np.array(hi) + pad - LO) / H).astype(int) + 1, N)
    s = tuple(slice(p, q) for p, q in zip(a, b)); return s, np.meshgrid(*(ax[i][s[i]] for i in range(3)), indexing="ij")
def rot(x=0, y=0, z=0):
    x, y, z = np.radians([x, y, z]); c, s = np.cos, np.sin
    return np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]]) @ np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]) @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]])
def blend(s, d, k, cut=False):
    a = F[s]
    if cut: d = -d; h = np.clip(.5 - .5 * (a - d) / k, 0, 1); F[s] = a * (1 - h) + d * h + k * h * (1 - h); return
    h = np.clip(.5 + .5 * (a - d) / k, 0, 1); F[s] = a * (1 - h) + d * h - k * h * (1 - h)
HEAD = None
def place(p):
    p = np.array(p, float)
    if HEAD and p[1] < -.46: p[1] = -.46 + (p[1] + .46) * MUZ                   # a shorter muzzle
    return HEAD[0] + HEAD[1] * (p - HEAD[0]) + HEAD[2] if HEAD else p
def ell(c, r, k=.02, turn=None, cut=False, mirror=False):
    c = place(c); r = np.array(r) * (HEAD[1] if HEAD else 1)
    for m in ((1, -1) if mirror else (1,)):
        cc = np.array(c, float) * (m, 1, 1); R = rot(*(turn or (0, 0, 0))); 
        if m < 0: R = np.diag([-1, 1, 1]) @ R @ np.diag([-1, 1, 1])
        q = max(r); s, P = box(cc - q, cc + q); p = np.stack([P[i] - cc[i] for i in range(3)], -1) @ R; r_ = np.array(r)
        k0 = np.linalg.norm(p / r_, axis=-1); k1 = np.linalg.norm(p / r_ ** 2, axis=-1); blend(s, (k0 * (k0 - 1) / np.maximum(k1, 1e-6)).astype(np.float32), k, cut)
def limb(a, b, ra, rb, k=.02, cut=False, mirror=False, flat=1.0):
    a, b = place(a), place(b); q = HEAD[1] if HEAD else 1; ra, rb = ra * q, rb * q
    for m in ((1, -1) if mirror else (1,)):
        A, B = np.array(a, float) * (m, 1, 1), np.array(b, float) * (m, 1, 1); q = max(ra, rb); s, P = box(np.minimum(A, B) - q, np.maximum(A, B) + q)
        p = np.stack([P[i] - A[i] for i in range(3)], -1); d = B - A; t = np.clip(p @ d / (d @ d), 0, 1); e = p - t[..., None] * d; e[..., 0] /= flat
        blend(s, (np.linalg.norm(e, axis=-1) - (ra + (rb - ra) * t)).astype(np.float32), k, cut)
# trunk
ell((0, -.095, .372), (.084, .175, .108), .03, (-6, 0, 0)); ell((0, -.13, .335), (.066, .13, .085), .03); ell((0, -.245, .372), (.058, .055, .075), .04)
ell((0, .09, .402), (.066, .16, .070), .05, (3, 0, 0)); ell((0, .215, .418), (.074, .100, .078), .045); limb((0, -.12, .462), (0, .20, .475), .030, .030, .05)
# neck, head
limb((0, -.18, .420), (0, -.322, .582), .080, .056, .05, flat=.92); limb((0, -.25, .36), (0, -.33, .55), .05, .040, .04)
HEAD = (C, K, OFF)
ell((0, -.386, .654), (.055, .066, .052), .03); ell((.030, -.405, .630), (.031, .042, .032), .022, mirror=True)
limb((0, -.435, .632), (0, -.528, .6165), .036, .0265, .020); ell((.0135, -.505, .604), (.0185, .040, .0215), .012, mirror=True); limb((0, -.40, .606), (0, -.516, .588), .030, .0140, .014)
ell((.023, -.432, .676), (.015, .018, .010), .016, mirror=True); limb((0, -.415, .709), (0, -.450, .674), .005, .006, .02, cut=True)
# eyes: lids around the ball, opened by an almond shape
E, G = np.array([.0315, -.441, .6595]), np.array([.62, -.78, .10]); G /= np.linalg.norm(G)
ell(E, (.0178, .0178, .0162), .008, mirror=True); ell(E + G * .0155, (.0126, .0160, .0071), .0025, (0, 8, 38), cut=True, mirror=True); ell(E, (.0134, .0134, .0134), .001, cut=True, mirror=True)
# nose and mouth
ell((0, -.5475, .6255), (.0175, .0125, .0130), .008); ell((.0085, -.5595, .6252), (.0044, .0055, .0036), .0025, (0, -20, 25), cut=True, mirror=True); limb((0, -.561, .620), (0, -.556, .601), .0012, .0012, .002, cut=True)
mz = lambda y: np.interp(y, [-.560, -.545, -.515, -.480, -.445], [.6010, .5970, .5935, .5950, .6060])       # height of the mouth line
lo, hi = place((-.05, -.565, .585)), place((.05, -.447, .612)); s_, P = box(lo, hi, 0); q = [(P[i] - HEAD[2][i] - HEAD[0][i]) / HEAD[1] + HEAD[0][i] for i in range(3)]; q[1] = np.where(q[1] < -.46, -.46 + (q[1] + .46) / MUZ, q[1])
slit = np.maximum(np.abs(q[2] - mz(q[1])) * 1.2 - .0008 - .0010 * np.clip((q[1] + .47) / .025, 0, 1) + .0010 * 0, -(F[s_] + .0034)); F[s_] = np.maximum(F[s_], -slit)       # a groove that follows the lips
# ears: thin hanging leaves
for c, r, t in (((.047, -.374, .683), (.018, .026, .012), (0, 38, 0)), ((.0625, -.376, .660), (.0068, .034, .030), (0, -16, 4)), ((.0705, -.381, .620), (.0056, .036, .040), (0, -6, 6)), ((.0735, -.387, .580), (.0050, .027, .036), (0, -2, 6))): ell(c, r, .014, t, mirror=True)
HEAD = None
# front legs
ell((.060, -.165, .425), (.030, .055, .088), .03, (28, 0, 0), mirror=True); limb((.064, -.215, .362), (.064, -.128, .290), .043, .031, .03, mirror=True)
limb((.063, -.126, .285), (.061, -.150, .125), .0290, .0185, .020, mirror=True); ell((.064, -.142, .245), (.0245, .031, .050), .02, mirror=True); ell((.061, -.150, .125), (.0180, .0190, .0190), .012, mirror=True); limb((.061, -.152, .118), (.061, -.172, .045), .0175, .0180, .012, mirror=True)
# hind legs
ell((.054, .195, .385), (.044, .088, .095), .035, (-14, 0, 0), mirror=True); limb((.060, .185, .37), (.068, .135, .275), .058, .038, .035, mirror=True); limb((.067, .137, .272), (.062, .272, .160), .0360, .0190, .024, mirror=True)
ell((.065, .195, .245), (.0250, .040, .034), .022, (35, 0, 0), mirror=True); ell((.062, .277, .158), (.0155, .0190, .0190), .012, mirror=True); limb((.062, .275, .150), (.062, .252, .045), .0172, .0180, .012, mirror=True)
# paws: four toes with grooves between them
for y in (-.180, .240):
    x0 = .061 if y < 0 else .062; ell((x0, y - .006, .0235), (.0265, .031, .0205), .014, mirror=True)
    for dx, dy in ((-.0195, -.022), (-.0068, -.033), (.0068, -.033), (.0195, -.022)): ell((x0 + dx, y + dy, .0160), (.0088, .0170, .0135), .0055, mirror=True)
    for dx in (-.0133, 0, .0133): limb((x0 + dx, y - .020, .036), (x0 + dx, y - .056, .010), .0014, .0016, .004, cut=True, mirror=True)
# tail
T = np.array([(0, .27, .455), (0, .34, .462), (0, .41, .490), (0, .462, .543), (0, .482, .610)]); u = np.linspace(0, 4, 33); T = np.stack([np.interp(u, range(5), T[:, i]) for i in range(3)], 1); T[1:-1] = ndimage.gaussian_filter1d(T, 3, axis=0)[1:-1]
for i in range(32): limb(T[i], T[i + 1], .024 - .017 * i / 32, .024 - .017 * (i + 1) / 32, .02 if i < 4 else .002)
F[:, :, ax[2] < .0025] = np.maximum(F[:, :, ax[2] < .0025], .002)                    # flat soles
F = ndimage.gaussian_filter(F, .7); v, f, n, _ = marching_cubes(F, 0, spacing=(H,) * 3); v += LO
lab, k = ndimage.label(F < 0); print("pieces", k, "verts", len(v), "faces", len(f), "size", (v.max(0) - v.min(0)).round(3))
np.savez(sys.argv[1], v=v.astype(np.float32), f=f.astype(np.int32))
