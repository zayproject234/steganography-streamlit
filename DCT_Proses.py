import numpy as np
from scipy.fftpack import dct

# === BLOK CITRA ASLI ===
blok_asli = np.array([
    [100, 150],
    [200, 250]
], dtype=float)

# === NORMALISASI (kurangi 128) ===
blok_normalisasi = blok_asli - 128
print("Blok setelah normalisasi:")
print(blok_normalisasi)

# === DCT 2D MANUAL (dengan normalisasi ortho, agar sesuai scipy) ===
def dct_2d_manual_ortho(block):
    N = block.shape[0]
    result = np.zeros((N, N))
    for u in range(N):
        for v in range(N):
            alpha_u = np.sqrt(1 / N) if u == 0 else np.sqrt(2 / N)
            alpha_v = np.sqrt(1 / N) if v == 0 else np.sqrt(2 / N)
            sum_val = 0
            for x in range(N):
                for y in range(N):
                    cosx = np.cos(((2 * x + 1) * u * np.pi) / (2 * N))
                    cosy = np.cos(((2 * y + 1) * v * np.pi) / (2 * N))
                    sum_val += block[x, y] * cosx * cosy
            result[u, v] = alpha_u * alpha_v * sum_val
    return result

# === Jalankan DCT Manual ===
dct_manual = dct_2d_manual_ortho(blok_normalisasi)
print("\nHasil DCT 2D manual (dengan normalisasi ortho):")
print(np.round(dct_manual, 2))

# === DCT 2D dari scipy (untuk verifikasi) ===
def dct2(block):
    return dct(dct(block.T, norm='ortho').T, norm='ortho')

dct_scipy = dct2(blok_normalisasi)
print("\nHasil DCT 2D dengan scipy:")
print(np.round(dct_scipy, 2))
