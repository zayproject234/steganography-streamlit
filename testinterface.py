import os
import shutil
import ttkbootstrap as tb
from tkinter import filedialog, messagebox
from stegano import lsb
from PIL import Image, ImageTk
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity, mean_squared_error

class LSBStegApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔒 LSB Steganography Tool")
        self.root.geometry("1000x650")

        self.input_image_path = None
        self.output_image_path = "gambar_lsb_stego.png"

        # Judul
        title_label = tb.Label(root, text="🔒 LSB Steganography Tool", font=("Segoe UI", 20, "bold"))
        title_label.pack(pady=10)

        # Frame atas untuk tombol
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

        # Label hasil metrik
        self.metrics_label = tb.Label(root, text="PSNR: - | SSIM: - | MSE: -", font=("Segoe UI", 12))
        self.metrics_label.pack(pady=10)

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
            stego = lsb.hide(self.input_image_path, pesan)
            stego.save(self.output_image_path, format="PNG")
            self.show_image(self.output_image_path, self.label_stego)
            self.calculate_metrics()
            messagebox.showinfo("Sukses", "Pesan berhasil disisipkan!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def extract_message(self):
        if not os.path.exists(self.output_image_path):
            messagebox.showerror("Error", "Belum ada gambar stego!")
            return
        try:
            pesan = lsb.reveal(self.output_image_path)
            messagebox.showinfo("Pesan Tersembunyi", pesan if pesan else "Tidak ada pesan ditemukan!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def calculate_metrics(self):
        img_asli = Image.open(self.input_image_path).convert("RGB")
        img_stego = Image.open(self.output_image_path).convert("RGB")

        np_asli = np.array(img_asli)
        np_stego = np.array(img_stego)

        psnr = peak_signal_noise_ratio(np_asli, np_stego)
        ssim = structural_similarity(np_asli, np_stego, channel_axis=2)
        mse = mean_squared_error(np_asli, np_stego)

        self.metrics_label.config(
            text=f"📊 PSNR: {psnr:.4f} | SSIM: {ssim:.6f} | MSE: {mse:.8f}"
        )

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
    LSBStegApp(app)
    app.mainloop()
