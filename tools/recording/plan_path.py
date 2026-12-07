import numpy as np, SimpleITK as sitk, sys, os, json
from scipy import ndimage as ndi
from skimage.filters import frangi
from skimage.graph import MCP_Geometric
from skimage.io import imsave
d = sys.argv[1]   # case folder with the VWI and its *_seg label
img = sitk.ReadImage(os.path.join(d, 'mr_pre_hn_dante_0.7_mm_caipi_2x2.nii.gz')); vol = sitk.GetArrayFromImage(img).astype(np.float32)
seg = sitk.GetArrayFromImage(sitk.ReadImage(os.path.join(d, 'mr_pre_hn_dante_0.7_mm_caipi_2x2_seg.nii.gz')))
sp = np.array(img.GetSpacing())[::-1]
c = np.argwhere(seg == 2).mean(0); R = 24.0
lo = np.maximum((c - R / sp).astype(int), 0); hi = np.minimum((c + R / sp).astype(int), vol.shape)
roi = ndi.gaussian_filter(vol[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]], 0.6)
lum = seg[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]] == 2
i_l = np.median(roi[lum]); i_t = np.percentile(roi, 60); print('lumen', i_l, 'tissue', i_t)
dd = np.clip((roi - i_l) / (i_t - i_l), 0, 1)
v = frangi(roi, sigmas=[r / 0.7 for r in (0.5, 0.75, 1.25, 1.75)], black_ridges=True); v = np.clip(v / np.percentile(v, 99.8), 0, 1)
score = (0.3 + 0.7 * np.sqrt(v)) * (1 - dd); cost = 1 / (0.1 + score)
cl = np.round(c - lo).astype(int); s = tuple(slice(x - 3, x + 4) for x in cl); q = np.unravel_index(np.argmax(score[s]), score[s].shape); seed = tuple(int(q[i] + s[i].start) for i in range(3))
m = MCP_Geometric(cost, fully_connected=True); cum, _ = m.find_costs([seed])
zz, yy, xx = np.indices(roi.shape); dist = np.sqrt(((np.stack([zz, yy, xx], -1) - np.array(seed)) * sp) ** 2).sum(-1) if False else np.linalg.norm((np.stack([zz, yy, xx], -1) - np.array(seed)) * sp, axis=-1)
L = float(sys.argv[2]) if len(sys.argv) > 2 else 18.0
shell = np.abs(dist - L) < 0.6
a = np.unravel_index(np.argmin(np.where(shell, cum, np.inf)), cum.shape)
da = np.linalg.norm((np.stack([zz, yy, xx], -1) - np.array(a)) * sp, axis=-1)
b = np.unravel_index(np.argmin(np.where(shell & (da > 1.3 * L), cum, np.inf)), cum.shape)
pa = m.traceback(a); pb = m.traceback(b); path = np.array(pa[::-1] + pb[1:]) + lo   # z,y,x full volume: a -> seed -> b
print('seed', np.array(seed) + lo, 'a', np.array(a) + lo, 'b', np.array(b) + lo, 'len', len(path), 'cum', cum[a], cum[b])
np.save(os.path.join(os.path.dirname(__file__), 'path_zyx.npy'), path)
# picture: for 3 planes through the seed, min-IP over +-2 voxels, path projected
P = path - lo; out = []
for ax in range(3):
    sl = [slice(None)] * 3; sl[ax] = slice(max(seed[ax] - 3, 0), seed[ax] + 4); im = roi[tuple(sl)].min(ax)
    im = np.clip(im / np.percentile(roi, 99), 0, 1); rgb = np.stack([im] * 3, -1); o = [i for i in range(3) if i != ax]
    for p in P: rgb[int(p[o[0]]), int(p[o[1]])] = (1, 1, 0)
    lm = lum.max(ax); rgb[lm] = rgb[lm] * 0.5 + np.array([1, 0, 0]) * 0.5
    rgb = np.kron(rgb, np.ones((4, 4, 1))); pad = np.zeros((300, 300, 3)); pad[:min(300, rgb.shape[0]), :min(300, rgb.shape[1])] = rgb[:300, :300]; out.append(pad)
imsave(os.path.join(os.path.dirname(__file__), 'plan.png'), (np.concatenate(out, 1) * 255).astype(np.uint8))
