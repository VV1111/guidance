import SimpleITK as sitk, numpy as np, sys, os
from scipy import ndimage as ndi
from skimage.io import imsave
nii = sitk.ReadImage(sys.argv[1]); a = sitk.GetArrayFromImage(nii).astype(np.float32)   # T, Z, Y, X
print('size', nii.GetSize(), 'spacing', nii.GetSpacing(), 'arr', a.shape)
base = a[:2].mean(0); peak_t = a.reshape(a.shape[0], -1).mean(1); print('mean per frame', peak_t.round(1))
enh = ndi.gaussian_filter(a.max(0) - base, (0, 1.5, 1.5)); z, y, x = np.unravel_index(np.argmax(enh), enh.shape)
print('max enhancement at slice(1-based)', z + 1, 'y', y, 'x', x, 'curve', a[:, z, y, x].round(0))
t = int(np.argmax(a[:, z, y, x])); print('peak frame (1-based)', t + 1)
im = a[t, z]; im = np.clip(im / np.percentile(im, 99.7), 0, 1); rgb = np.stack([im] * 3, -1); rgb[max(y - 6, 0):y + 7, x] = (1, 0, 0); rgb[y, max(x - 6, 0):x + 7] = (1, 0, 0)
imsave(os.path.join(os.path.dirname(__file__), 'aif.png'), (rgb * 255).astype(np.uint8))
