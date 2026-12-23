# Step 3: colour, roughness and hair detail for every texel, worked out from its place on the body.
# uv run --with numpy --with scipy --with pillow python coat.py work_folder out_folder
import sys, numpy as np
from scipy import ndimage
from PIL import Image
W, O = sys.argv[1:]; rng = np.random.default_rng(4)
P4, N4, A, NB = (np.load(f"{W}/{n}.npy") for n in ("position", "surface", "ao", "normal")); M = np.linalg.norm(N4[..., :3], axis=2) > .5; S = M.shape[0]
P, N = P4[M][:, :3].astype(np.float32), N4[M][:, :3]; N = N / np.linalg.norm(N, axis=1, keepdims=True)
x, y, z = P.T; ax = np.abs(x)
vol = rng.random((96, 96, 96), np.float32)
def noise(p, cell): return ndimage.map_coordinates(vol, (p / cell).T, order=1, mode="grid-wrap")
def fbm(p, cell): return sum(noise(p + i * .37, cell / 2 ** i) * .5 ** i for i in range(4)) / 1.875
from shape import flow, ss, head, SPEC, NAME, COAT, COLOURS, paint, contrast                                     # which way the hair lies
D = flow(P); D -= N * (D * N).sum(1, keepdims=True); D /= np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-6)
def hair(cell, length, steps=14): return sum(noise(P + D * t, cell) for t in np.linspace(-length / 2, length / 2, steps)) / steps
h1, h2 = hair(.0011, .016), hair(.0024, .030); h1 = (h1 - h1.mean()) / h1.std(); h2 = (h2 - h2.mean()) / h2.std(); strand = h1 * .65 + h2 * .5
hq = head(P); hx, hy, hz = hq.T; hax = np.abs(hx)
ear = (hax > .058) & (y < -.30) & (z > .44)
inhead = np.where(ear, 1, ss(-.27, -.30, y) * ss(.50, .54, z))
# coat: 0 base, 1 second, 2 third colour, with hairy borders
wob = (fbm(P, .07) - .5) * 1.1 + (fbm(P, .02) - .5) * .35 + h2 * .035
def patch(c, r): return np.linalg.norm((P - np.array(c)) / np.array(r), axis=1) - 1 + wob * .8
L = x > 0
big = 9.
def patches(c):
    d = [patch(q["at"], q["size"]) for q in SPEC["patches"] if q["colour"] == c]; return np.minimum.reduce(d) if d else np.full(len(P), big)
org, blk = patches("second"), patches("third"); FACE = SPEC["face"]
blaze = .010 + .020 * ss(.655, .70, hz) * 0 + .012 * ss(-.47, -.53, hy) + (fbm(P, .03) - .5) * .012 + h2 * .0006
mask = np.minimum(hax - blaze, (hz - (.612 + .010 * ss(-.47, -.43, hy) + (fbm(P, .02) - .5) * .02)))               # the two halves of the face
mask = np.minimum(mask, .012 * (hy + .497 - .45 * (hz - .63) + (fbm(P, .018) - .5) * .035 + h2 * .0012) / .02); mask = np.where((hax > .058) , .02, mask)
half = -mask / .012 if FACE["blaze"] else np.where(hax > .058, -.02, .497 * 0 - (hy + .497 - .45 * (hz - .63) + (fbm(P, .018) - .5) * .035) / .02) if FACE["muzzle"] else np.full(len(P), -1.)
side = lambda c: np.where((L & (FACE["left"] == c)) | (~L & (FACE["right"] == c)), half, big)
fo, fb = side("second"), side("third")
face = np.where(ear, 1, ss(-.262, -.272, y + wob * .035) * ss(.50, .54, z)); org = np.where(face > .5, fo, org); blk = np.where(face > .5, fb, blk)
if SPEC["socks"]: legw = (SPEC["socks"] + (fbm(P, .04) - .5) * .05 - z) / .02; org, blk = np.maximum(org, legw), np.maximum(blk, legw)            # socks in the base colour
if SPEC["tail_tip"]: tip = ss(.575, .592, z + h2 * .004) * (y > .38) > .5; org, blk = np.where(tip, big, org), np.where(tip, big, blk)
sh = lambda d: 1 / (1 + np.exp(np.clip(d * 26, -40, 40)))
kb = sh(blk); ko = sh(org) * (1 - kb)
tone = fbm(P, .05); DET = [contrast(c, .22, .12, .045) for c in COAT]; DARK = [contrast(c, 1, .15, 0) for c in COAT]; dark = DARK[0] * (1 - ko - kb) + DARK[1] * ko + DARK[2] * kb
white = paint(COAT[0]) * (1 + .05 * (tone[:, None] - .5)); white = white * (1 - .10 * ss(.33, .27, z)[:, None] * np.array([.6, 1, 1.6]))
orange = paint(COAT[1]) * (1 + .5 * (tone[:, None] - .5)); orange = orange * (1 - .22 * ss(.44, .50, z)[:, None])
black = paint(COAT[2]) * (1 + .6 * (tone[:, None] - .5))
C = white * (1 - ko - kb)[:, None] + orange * ko[:, None] + black * kb[:, None]
C = C * (1 + np.clip(strand, -2.5, 2.5)[:, None] * (np.array([DET[0]]) * (1 - ko - kb)[:, None] + DET[1] * ko[:, None] + DET[2] * kb[:, None]))
rough = np.full(len(P), .72) - .14 * dark; fur = np.ones(len(P))
# ticking on the muzzle
def over(k, col, r=None, f=0.):
    global C, rough, fur
    k = np.clip(k, 0, 1); C = C * (1 - k[:, None]) + np.array(col) * k[:, None]; fur = fur * (1 - k) + f * k
    if r is not None: rough = rough * (1 - k) + r * k
dots = ss(.70, .78, noise(P, .0042)) * ss(-.455, -.49, hy) * ss(-.553, -.545, hy) * inhead * (hz < .612); over(dots * .55 * (DARK[0] < .1), (.25, .19, .16), None, 1)
mz = np.interp(hy, [-.560, -.545, -.515, -.480, -.445], [.6010, .5970, .5935, .5950, .6060]); inm = inhead * (hy < -.443) * (hax < .05)
over(ss(.0036, .0008, np.abs(hz - mz)) * ss(-.446, -.462, hy) * inm * .85, (.055, .036, .036), .45)
nose = np.linalg.norm((hq - [0, -.5505, .6255]) / [.0188, .0145, .0142], axis=1); nk = ss(1.10, .98, nose) * (hy < -.541); over(nk, (.030, .026, .028), .36); peb = noise(P, .0016) * nk
phil = ss(.0022, .0008, hax) * (hy < -.548) * (hz < .618) * (hz > .598) * inhead; over(phil, (.05, .035, .035), .4)
E, G = np.array([.0315, -.441, .6595]), np.array([.62, -.78, .10]); G = G / np.linalg.norm(G); q = np.stack([hax, hy, hz], 1) - E; er = np.linalg.norm(q, axis=1)
over(inhead * ss(.0172, .0156, er) * ss(.0060, .0085, q @ G), (.035, .024, .022), .35); over(inhead * ss(.0225, .0165, er) * .5 * ss(.004, .010, q @ G), (.06, .04, .035), None, .6)
pad = (N[:, 2] < -.75) * (z < .006); over(pad.astype(float), (.10, .075, .075), .8)
inner = inhead * ss(.060, .062, hax) * ss(.1, -.35, N[:, 0] * np.sign(x)); over(inner * .55 * (1 - .75 * dark), (.50, .33, .28), .7, .5)
# hair relief, turned into a tangent normal map with the real size of each texel
H = np.zeros((S, S), np.float32); H[M] = strand * fur * .00016 + peb * .00035
Q = np.zeros((S, S, 3), np.float32); Q[M] = P
def grad(a, axis):
    d = (np.roll(a, -1, axis) - np.roll(a, 1, axis)) / 2; ok = M & np.roll(M, -1, axis) & np.roll(M, 1, axis); return d, ok
hu, ok1 = grad(H, 1); hv, ok2 = grad(H, 0); pu, _ = grad(Q, 1); pv, _ = grad(Q, 0); su, sv = np.linalg.norm(pu, axis=2), np.linalg.norm(pv, axis=2); ok = ok1 & ok2 & (su > 1e-6) & (sv > 1e-6) & (su < .004) & (sv < .004)
nx = np.where(ok, -hu / np.maximum(su, 1e-6), 0); ny = np.where(ok, hv / np.maximum(sv, 1e-6), 0)
B = NB[..., :3] * 2 - 1; bz = np.maximum(B[..., 2], .2); n = np.stack([B[..., 0] / bz + np.clip(nx, -.9, .9), B[..., 1] / bz + np.clip(ny, -.9, .9), np.ones((S, S))], 2); n /= np.linalg.norm(n, axis=2, keepdims=True)
ao = np.clip(A[..., 0], 0, 1); ao = .25 + .75 * ao
idx = ndimage.distance_transform_edt(~M, return_distances=False, return_indices=True)               # spread colours past the island borders
def full(v, cols):
    a = np.zeros((S, S, cols), np.float32); a[M] = v.reshape(-1, cols); return a[idx[0], idx[1]]
save = lambda a, n: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{O}/{n}", quality=94, subsampling=0)
disp = full(np.clip(C, 0, 1) ** (1 / 1.45), 3); save(disp, f"{NAME}_basecolor.jpg")
save((n * .5 + .5)[idx[0], idx[1]], f"{NAME}_normal.png"); orm = np.stack([ao[idx[0], idx[1]], full(rough + strand * .03, 1)[..., 0], np.zeros((S, S))], 2); save(orm, f"{NAME}_orm.jpg")
np.savez(f"{W}/coat.npz", kind=np.stack([(1 - ko - kb), ko, kb], 1).argmax(1).astype(np.int8), P=P, fur=fur.astype(np.float32))
print("texels used", round(M.mean(), 3), "share of base/second/third", [round(float(v), 2) for v in ((1 - ko - kb).mean(), ko.mean(), kb.mean())])
