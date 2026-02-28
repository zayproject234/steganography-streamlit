import os
import cv2
import shutil
import numpy as np
import ttkbootstrap as tb
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from skimage.metrics import peak_signal_noise_ratio, structural_similarity, mean_squared_error

class F5StegApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔒 F5 Steganography Tool (Simulasi)")
        self.root.geometry("1000x650")

        self.input_image_path = None
        self.output_image_path = "gambar_stego_f5.png"

        # Judul
        title_label = tb.Label(root, text="🔒 F5 Steganography ", font=("Segoe UI", 20, "bold"))
        title_label.pack(pady=10)

        # Tombol kontrol
        frame_top = tb.Frame(root)
        frame_top.pack(pady=5)

        tb.Button(frame_top, text="📂 Pilih Gambar", bootstyle="primary", command=self.load_image).grid(row=0, column=0, padx=5)
        tb.Button(frame_top, text="💾 Embed Pesan", bootstyle="success", command=self.embed_message).grid(row=0, column=1, padx=5)
        tb.Button(frame_top, text="🔍 Extract Pesan", bootstyle="warning", command=self.extract_message).grid(row=0, column=2, padx=5)
        tb.Button(frame_top, text="⬇️ Save Asli", bootstyle="info", command=self.save_original).grid(row=0, column=3, padx=5)
        tb.Button(frame_top, text="⬇️ Save Stego", bootstyle="info", command=self.save_stego).grid(row=0, column=4, padx=5)

        # Input pesan
        msg_frame = tb.LabelFrame(root, text="Pesan Rahasia")
        msg_frame.pack(pady=10, fill="x", padx=20)
        self.entry_message = tb.Entry(msg_frame, width=100)
        self.entry_message.pack(pady=5, padx=10)

        # Frame gambar
        frame_img = tb.Frame(root)
        frame_img.pack(pady=10)

        self.label_original = tb.Label(frame_img, text="Gambar Asli", bootstyle="secondary")
        self.label_original.grid(row=0, column=0, padx=15)
        self.label_stego = tb.Label(frame_img, text="Gambar Stego", bootstyle="secondary")
        self.label_stego.grid(row=0, column=1, padx=15)

        # Label metrik
        self.metrics_label = tb.Label(root, text="PSNR: - | SSIM: - | MSE: -", font=("Segoe UI", 12))
        self.metrics_label.pack(pady=10)

        # Variabel untuk pesan
        self.hidden_message = None

    def f5_embed(self, img, message):
        """Simulasi penyisipan ala F5 (sederhana)"""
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

    def f5_extract(self, img):
        """Ekstraksi pesan dari simulasi F5"""
        bits = []
        for i in range(img.shape[0]):
            for j in range(img.shape[1]):
                for k in range(3):
                    bits.append('1' if img[i, j, k] % 2 == 0 else '0')

        chars = []
        for i in range(0, len(bits), 8):
            byte = bits[i:i+8]
            if len(byte) < 8:
                break
            char = chr(int(''.join(byte), 2))
            chars.append(char)
        return ''.join(chars).strip("\x00")

    def evaluate(self, original, stego):
        psnr = peak_signal_noise_ratio(original, stego)
        ssim = structural_similarity(original, stego, channel_axis=2)
        mse = mean_squared_error(original, stego)
        return psnr, ssim, mse

    def load_image(self):
        path = filedialog.askopenfilename(filetypes=[("PNG Images", "*.png")])
        if not path:
            return
        self.input_image_path = path
        self.show_image(self.input_image_path, self.label_original)

    def show_image(self, path, label_widget):
        img = Image.open(path).convert("RGB")
        img.thumbnail((400, 400))
        img_tk = ImageTk.PhotoImage(img)
        label_widget.config(image=img_tk, text="")
        label_widget.image = img_tk

    def embed_message(self):
        if not self.input_image_path:
            messagebox.showerror("Error", "Pilih gambar terlebih dahulu!")
            return
        pesan = self.entry_message.get()
        if not pesan:
            messagebox.showerror("Error", "Masukkan pesan rahasia!")
            return

        try:
            img = cv2.imread(self.input_image_path)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

            img_stego = self.f5_embed(img, pesan)
            img_stego_bgr = cv2.cvtColor(img_stego, cv2.COLOR_RGB2BGR)
            cv2.imwrite(self.output_image_path, img_stego_bgr)

            self.show_image(self.output_image_path, self.label_stego)

            psnr, ssim, mse = self.evaluate(img, img_stego)
            self.metrics_label.config(
                text=f"📊 PSNR: {psnr:.4f} | SSIM: {ssim:.6f} | MSE: {mse:.8f}"
            )

            self.hidden_message = pesan
            messagebox.showinfo("Sukses", "Pesan berhasil disisipkan!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def extract_message(self):
        if not os.path.exists(self.output_image_path):
            messagebox.showerror("Error", "Belum ada gambar stego!")
            return
        try:
            img_stego = cv2.imread(self.output_image_path)
            img_stego = cv2.cvtColor(img_stego, cv2.COLOR_BGR2RGB)

            pesan = self.f5_extract(img_stego)
            messagebox.showinfo("Pesan Tersembunyi", pesan if pesan else "Tidak ada pesan ditemukan!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def save_original(self):
        if not self.input_image_path:
            messagebox.showerror("Error", "Tidak ada gambar asli untuk disimpan!")
            return
        save_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Files", "*.png")])
        if save_path:
            shutil.copy(self.input_image_path, save_path)
            messagebox.showinfo("Sukses", f"Gambar asli berhasil disimpan ke:\n{save_path}")

    def save_stego(self):
        if not os.path.exists(self.output_image_path):
            messagebox.showerror("Error", "Tidak ada gambar stego untuk disimpan!")
            return
        save_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Files", "*.png")])
        if save_path:
            shutil.copy(self.output_image_path, save_path)
            messagebox.showinfo("Sukses", f"Gambar stego berhasil disimpan ke:\n{save_path}")

if __name__ == "__main__":
    app = tb.Window(themename="cosmo")  # Pilihan tema: cosmo, flatly, darkly, cyborg, litera, dll.
    F5StegApp(app)
    app.mainloop()
