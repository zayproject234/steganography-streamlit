import io
import os
import tempfile
import numpy as np
from PIL import Image
import streamlit as st
from skimage.metrics import peak_signal_noise_ratio, structural_similarity, mean_squared_error

# --- Opsional LSB via stegano (diaktifkan saat dipilih) ---
try:
    from stegano import lsb as stegano_lsb
    STEGANO_OK = True
except Exception:
    STEGANO_OK = False

st.set_page_config(page_title="Steganography LSB & F5 (Web)", layout="wide")

# -------------------------- UTIL --------------------------
def pil_to_bytes(img: Image.Image, fmt="PNG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()

def pil_to_np(img: Image.Image) -> np.ndarray:
    return np.array(img.convert("RGB"))

def np_to_pil(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(arr.astype(np.uint8), mode="RGB")

def compute_metrics(img_a: np.ndarray, img_b: np.ndarray):
    # pastikan uint8 dan shape sama
    a = img_a.astype(np.uint8)
    b = img_b.astype(np.uint8)
    psnr = peak_signal_noise_ratio(a, b, data_range=255)
    ssim = structural_similarity(a, b, channel_axis=2, data_range=255)
    mse  = mean_squared_error(a, b)
    return psnr, ssim, mse

# --------------------- F5 (SIMPLIFIKASI) -------------------
# Catatan: Ini BUKAN implementasi F5 asli (yang bekerja di domain DCT/JPEG).
# Ini simulasi sederhana untuk keperluan demo UI.
def f5_embed_sim(rgb_arr: np.ndarray, message: str) -> np.ndarray:
    bin_msg = ''.join(f"{ord(c):08b}" for c in message)
    h, w, c = rgb_arr.shape
    out = rgb_arr.copy()
    idx = 0
    for i in range(h):
        for j in range(w):
            for k in range(c):
                if idx >= len(bin_msg):
                    return out
                bit = int(bin_msg[idx])
                val = out[i, j, k]
                if bit == 1 and val > 0:
                    out[i, j, k] = val - 1
                idx += 1
    return out

def f5_extract_sim(rgb_arr: np.ndarray, max_chars: int = 4096) -> str:
    # Heuristik: ambil paritas piksel sebagai bit lalu susun byte
    h, w, c = rgb_arr.shape
    bits = []
    for i in range(h):
        for j in range(w):
            for k in range(c):
                bits.append('1' if rgb_arr[i, j, k] % 2 == 0 else '0')
                if len(bits) >= max_chars * 8:
                    break
            if len(bits) >= max_chars * 8:
                break
        if len(bits) >= max_chars * 8:
            break

    chars = []
    for i in range(0, len(bits), 8):
        byte = bits[i:i+8]
        if len(byte) < 8:
            break
        try:
            ch = chr(int(''.join(byte), 2))
        except ValueError:
            break
        chars.append(ch)
    # Hasil bisa berisi noise/karakter kosong; trim null
    return ''.join(chars).rstrip('\x00')

# ---------------------- SIDEBAR ----------------------------
st.sidebar.title("Konfigurasi")
method = st.sidebar.selectbox("Metode Steganography", ["LSB (stegano)", "F5 (simulasi)"])
uploaded = st.sidebar.file_uploader("Upload Gambar (PNG)", type=["png"])
secret = st.sidebar.text_area("Pesan Rahasia", height=100, placeholder="Tulis pesan di sini...")
embed_clicked = st.sidebar.button("💾 Embed Pesan")
extract_clicked = st.sidebar.button("🔍 Extract Pesan")

# State untuk simpan hasil terakhir
if "orig_img" not in st.session_state: st.session_state.orig_img = None
if "stego_img" not in st.session_state: st.session_state.stego_img = None
if "stego_bytes" not in st.session_state: st.session_state.stego_bytes = None

st.title("🔒 Steganography Web App — LSB & F5 (Simulasi)")
st.caption("Upload gambar PNG, pilih metode, sisipkan atau ekstrak pesan, dan bandingkan kualitas (PSNR/SSIM/MSE).")

# ---------------------- LOAD & PREVIEW ---------------------
if uploaded:
    orig_img = Image.open(uploaded).convert("RGB")
    st.session_state.orig_img = orig_img
else:
    st.info("Silakan upload gambar PNG di sidebar.")
    orig_img = None

# --------------------------- EMBED -------------------------
if embed_clicked:
    if orig_img is None:
        st.error("Upload gambar terlebih dahulu.")
    elif method.startswith("LSB") and not STEGANO_OK:
        st.error("Library `stegano` belum tersedia. Jalankan `pip install stegano` lalu restart app.")
    elif not secret:
        st.error("Masukkan pesan rahasia terlebih dahulu.")
    else:
        try:
            if method.startswith("LSB"):
                # stegano.lsb.hide butuh path; simpan sementara
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_in:
                    orig_img.save(tmp_in.name, format="PNG")
                    steg_pil = stegano_lsb.hide(tmp_in.name, secret)  # -> PIL image
                stego_img = steg_pil.convert("RGB")

            else:  # F5 simulasi
                arr = pil_to_np(orig_img)
                stego_arr = f5_embed_sim(arr, secret)
                stego_img = np_to_pil(stego_arr)

            st.session_state.stego_img = stego_img
            st.session_state.stego_bytes = pil_to_bytes(stego_img, "PNG")
            st.success("Pesan berhasil disisipkan (Embed). Gulir ke bawah untuk melihat hasil dan metrik.")
        except Exception as e:
            st.exception(e)

# -------------------------- EXTRACT ------------------------
if extract_clicked:
    if st.session_state.stego_img is None:
        st.warning("Belum ada gambar stego. Embed dulu atau upload gambar stego (fitur upload khusus stego belum disediakan).")
    else:
        try:
            if method.startswith("LSB"):
                # Simpan stego sementara untuk diproses stegano.reveal
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_out:
                    st.session_state.stego_img.save(tmp_out.name, format="PNG")
                    msg = stegano_lsb.reveal(tmp_out.name) if STEGANO_OK else None
                if msg:
                    st.success("Pesan terdeteksi (LSB):")
                    st.code(msg)
                else:
                    st.warning("Tidak ada pesan terdeteksi (LSB).")
            else:
                msg = f5_extract_sim(pil_to_np(st.session_state.stego_img))
                if msg and any(ch.isprintable() for ch in msg):
                    st.success("Pesan (hasil ekstraksi simulasi F5):")
                    st.code(msg)
                else:
                    st.warning("Ekstraksi F5 simulasi tidak menemukan pesan yang jelas.")
        except Exception as e:
            st.exception(e)

# --------------------- TAMPILKAN HASIL ---------------------
col1, col2 = st.columns(2, gap="large")

with col1:
    st.subheader("Gambar Asli")
    if st.session_state.orig_img is not None:
        st.image(st.session_state.orig_img, use_container_width=True)
    else:
        st.image(np.zeros((300, 300, 3), dtype=np.uint8), caption="Belum ada gambar", use_container_width=True)

with col2:
    st.subheader("Gambar Stego")
    if st.session_state.stego_img is not None:
        st.image(st.session_state.stego_img, use_container_width=True)
        st.download_button(
            "⬇️ Download Gambar Stego (PNG)",
            data=st.session_state.stego_bytes,
            file_name="stego.png",
            mime="image/png",
            use_container_width=True
        )
    else:
        st.info("Belum ada gambar stego.")

# ------------------------ METRIK ---------------------------
st.subheader("📊 Kualitas Gambar (PSNR / SSIM / MSE)")
if st.session_state.orig_img is not None and st.session_state.stego_img is not None:
    a = pil_to_np(st.session_state.orig_img)
    b = pil_to_np(st.session_state.stego_img)
    try:
        psnr, ssim, mse = compute_metrics(a, b)
        st.markdown(f"**PSNR:** `{psnr:.4f}`  |  **SSIM:** `{ssim:.6f}`  |  **MSE:** `{mse:.8f}`")
    except Exception as e:
        st.exception(e)
else:
    st.info("Metrik akan muncul setelah Anda melakukan embed dan menghasilkan gambar stego.")
