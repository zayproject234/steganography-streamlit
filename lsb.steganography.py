from stegano import lsb
from PIL import Image
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity, mean_squared_error
import matplotlib.pyplot as plt
import os

# Langkah 1: Tentukan path file
input_image = "textures_and_nature/flower/image0000.png"
output_image = "gambar_lsb_stego.png"
pesan_rahasia = "Ini adalah pesan rahasia."

# Langkah 2: Cek apakah gambar tersedia
if not os.path.exists(input_image):
    print("❌ File tidak ditemukan:", input_image)
    exit()
else:
    print("✅ File ditemukan:", input_image)

# Langkah 3: Sisipkan pesan menggunakan PIL
stego = lsb.hide(input_image, pesan_rahasia)
stego.save(output_image, format="PNG")

# Langkah 4: Ekstraksi pesan
pesan_tersembunyi = lsb.reveal(output_image)
print("Pesan yang berhasil diambil:", pesan_tersembunyi)

# Langkah 5: Evaluasi Kualitas Visual (dengan PIL + NumPy)
img_asli = Image.open(input_image).convert("RGB")
img_stego = Image.open(output_image).convert("RGB")

np_asli = np.array(img_asli)
np_stego = np.array(img_stego)

# Hitung metrik
psnr = peak_signal_noise_ratio(np_asli, np_stego)
ssim = structural_similarity(np_asli, np_stego, channel_axis=2)
mse = mean_squared_error(np_asli, np_stego)

print("Nilai PSNR:", psnr)
print("Nilai SSIM:", ssim)
print("Nilai MSE :", mse)

# Langkah 6: Visualisasi
plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.imshow(img_asli)
plt.title("Gambar Asli")
plt.axis("off")

plt.subplot(1, 2, 2)
plt.imshow(img_stego)
plt.title("Gambar Stego (LSB - PIL)")
plt.axis("off")
plt.tight_layout()
plt.show()
