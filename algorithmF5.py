import cv2
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity, mean_squared_error
import matplotlib.pyplot as plt
import os

# ==== INPUT & PESAN ====
input_image = "textures_and_nature/flower/image0000.png"
output_image = "gambar_stego_f5.png"
pesan = "Ini adalah pesan rahasia."

# ==== CEK FILE ====
if not os.path.exists(input_image):
    print("❌ Gambar tidak ditemukan:", input_image)
    exit()
else:
    print("✅ Gambar ditemukan:", input_image)

# ==== FUNGSI SIMULASI F5 ====
def f5_embed(img, message):
    binary_message = ''.join(format(ord(c), '08b') for c in message)
    msg_index = 0
    stego = img.copy()

    for i in range(img.shape[0]):
        for j in range(img.shape[1]):
            for k in range(3):  # RGB channels
                if msg_index >= len(binary_message):
                    return stego
                bit = int(binary_message[msg_index])
                pixel_value = img[i, j, k]
                if bit == 1 and pixel_value > 0:
                    stego[i, j, k] = pixel_value - 1
                msg_index += 1
    return stego

# ==== FUNGSI EVALUASI ====
def evaluate(original, stego):
    psnr = peak_signal_noise_ratio(original, stego)
    ssim = structural_similarity(original, stego, channel_axis=2)
    mse = mean_squared_error(original, stego)
    return psnr, ssim, mse

# ==== PROSES ====
# Baca gambar asli dan konversi ke RGB
img = cv2.imread(input_image)
img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

# Sisipkan pesan dengan F5
img_stego = f5_embed(img, pesan)

# Simpan hasil stego dalam BGR agar sesuai untuk cv2.imwrite()
img_stego_bgr = cv2.cvtColor(img_stego, cv2.COLOR_RGB2BGR)
cv2.imwrite(output_image, img_stego_bgr)

# Evaluasi kualitas
psnr, ssim, mse = evaluate(img, img_stego)
print("PSNR:", psnr)
print("SSIM:", ssim)
print("MSE :", mse)

# Visualisasi
plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.imshow(img)
plt.title("Gambar Asli")
plt.axis("off")

plt.subplot(1, 2, 2)
plt.imshow(img_stego)
plt.title("Gambar Stego (Simulasi F5)")
plt.axis("off")
plt.show()
