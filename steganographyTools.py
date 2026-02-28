import io
import os
import tempfile
import numpy as np
from PIL import Image
import streamlit as st
from skimage.metrics import peak_signal_noise_ratio, structural_similarity, mean_squared_error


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
    a = img_a.astype(np.uint8)
    b = img_b.astype(np.uint8)
    psnr = peak_signal_noise_ratio(a, b, data_range=255)
    ssim = structural_similarity(a, b, channel_axis=2, data_range=255)
    mse  = mean_squared_error(a, b)
    return psnr, ssim, mse

# =============================================================
# F5 ADAPTASI PNG — Matrix Encoding (Parity XOR)
# =============================================================

DELIMITER = "$$END$$"

def str_to_bits(text: str) -> list:
    bits = []
    for ch in text:
        b = format(ord(ch), '08b')
        bits.extend([int(x) for x in b])
    return bits

def bits_to_str(bits: list) -> str:
    chars = []
    for i in range(0, len(bits) - 7, 8):
        byte = bits[i:i+8]
        val = int(''.join(str(b) for b in byte), 2)
        chars.append(chr(val))
    return ''.join(chars)

def f5_embed(rgb_arr: np.ndarray, message: str) -> np.ndarray:
    full_message = message + DELIMITER
    bits = str_to_bits(full_message)
    flat = rgb_arr.flatten().copy().astype(np.int32)
    n = len(flat)
    block_size = 3
    max_bits = n // block_size
    if len(bits) > max_bits:
        raise ValueError(f"Pesan terlalu panjang! Maks {max_bits // 8} karakter.")
    for b in range(len(bits)):
        start = b * block_size
        v0 = flat[start]
        v1 = flat[start + 1]
        v2 = flat[start + 2]
        current_parity = (v0 & 1) ^ (v1 & 1) ^ (v2 & 1)
        target_bit = bits[b]
        if current_parity != target_bit:
            if flat[start] < 255:
                flat[start] += 1
            else:
                flat[start] -= 1
    result = flat.reshape(rgb_arr.shape).clip(0, 255).astype(np.uint8)
    return result

def f5_extract(rgb_arr: np.ndarray) -> str:
    flat = rgb_arr.flatten().astype(np.int32)
    n = len(flat)
    block_size = 3
    max_blocks = n // block_size
    bits = []
    for b in range(max_blocks):
        start = b * block_size
        v0 = flat[start]
        v1 = flat[start + 1]
        v2 = flat[start + 2]
        parity = (v0 & 1) ^ (v1 & 1) ^ (v2 & 1)
        bits.append(parity)
        if len(bits) >= 8 and len(bits) % 8 == 0:
            text_so_far = bits_to_str(bits)
            if DELIMITER in text_so_far:
                return text_so_far.split(DELIMITER)[0]
    return bits_to_str(bits)

# ---------------------- SESSION STATE ----------------------
if "orig_img" not in st.session_state: st.session_state.orig_img = None
if "stego_img" not in st.session_state: st.session_state.stego_img = None
if "stego_bytes" not in st.session_state: st.session_state.stego_bytes = None
if "metrics_lsb" not in st.session_state: st.session_state.metrics_lsb = None
if "metrics_f5" not in st.session_state: st.session_state.metrics_f5 = None

# ---------------------- SIDEBAR ----------------------------
st.sidebar.title("Konfigurasi")
method = st.sidebar.selectbox("Metode Steganography", ["LSB", "F5"])
uploaded = st.sidebar.file_uploader("Upload Gambar (PNG)", type=["png"])
secret = st.sidebar.text_area("Pesan Rahasia", height=100, placeholder="Tulis pesan di sini...")
embed_clicked = st.sidebar.button("💾 Embed Pesan")
extract_clicked = st.sidebar.button("🔍 Extract Pesan")

st.title("🔒 Steganography Web — LSB & F5")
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
    elif method == "LSB" and not STEGANO_OK:
        st.error("Library `stegano` belum tersedia. Jalankan `pip install stegano` lalu restart app.")
    elif not secret:
        st.error("Masukkan pesan rahasia terlebih dahulu.")
    else:
        try:
            if method == "LSB":
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_in:
                    orig_img.save(tmp_in.name, format="PNG")
                    steg_pil = stegano_lsb.hide(tmp_in.name, secret)
                stego_img = steg_pil.convert("RGB")
            else:
                arr = pil_to_np(orig_img)
                stego_arr = f5_embed(arr, secret)
                stego_img = np_to_pil(stego_arr)

            st.session_state.stego_img = stego_img
            st.session_state.stego_bytes = pil_to_bytes(stego_img, "PNG")

            # Simpan metrik per metode
            a = pil_to_np(orig_img)
            b = pil_to_np(stego_img)
            psnr, ssim, mse = compute_metrics(a, b)
            if method == "LSB":
                st.session_state.metrics_lsb = (psnr, ssim, mse)
            else:
                st.session_state.metrics_f5 = (psnr, ssim, mse)

            st.success(f"✅ Pesan berhasil disisipkan dengan metode {method}!")
        except ValueError as ve:
            st.error(str(ve))
        except Exception as e:
            st.exception(e)

# -------------------------- EXTRACT ------------------------
if extract_clicked:
    if st.session_state.stego_img is None:
        st.warning("Belum ada gambar stego. Lakukan Embed terlebih dahulu.")
    else:
        try:
            if method == "LSB":
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_out:
                    st.session_state.stego_img.save(tmp_out.name, format="PNG")
                    msg = stegano_lsb.reveal(tmp_out.name) if STEGANO_OK else None
                if msg:
                    st.success("✅ Pesan terdeteksi (LSB):")
                    st.code(msg)
                else:
                    st.warning("Tidak ada pesan terdeteksi (LSB).")
            else:
                msg = f5_extract(pil_to_np(st.session_state.stego_img))
                if msg:
                    st.success("✅ Pesan berhasil diekstrak (F5):")
                    st.code(msg)
                else:
                    st.warning("Ekstraksi F5 tidak menemukan pesan.")
        except Exception as e:
            st.exception(e)

# --------------------- TAMPILKAN GAMBAR ---------------------
col1, col2 = st.columns(2, gap="large")
with col1:
    st.subheader("🖼️ Gambar Asli")
    if st.session_state.orig_img is not None:
        st.image(st.session_state.orig_img, use_container_width=True)
    else:
        st.image(np.zeros((300, 300, 3), dtype=np.uint8), caption="Belum ada gambar", use_container_width=True)

with col2:
    st.subheader("🔒 Gambar Stego")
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

# ------------------------ METRIK SAAT INI ------------------
st.subheader("📊 Kualitas Gambar (PSNR / SSIM / MSE)")
if st.session_state.orig_img is not None and st.session_state.stego_img is not None:
    a = pil_to_np(st.session_state.orig_img)
    b = pil_to_np(st.session_state.stego_img)
    try:
        psnr, ssim, mse = compute_metrics(a, b)
        m1, m2, m3 = st.columns(3)
        m1.metric("PSNR (dB)", f"{psnr:.4f}")
        m2.metric("SSIM", f"{ssim:.6f}")
        m3.metric("MSE", f"{mse:.8f}")
        st.info(
            f"📌 **Interpretasi:**  "
            f"PSNR {psnr:.2f} dB → {'✅ Sangat baik (>40 dB)' if psnr > 40 else '⚠️ Perlu dievaluasi'}  |  "
            f"SSIM {ssim:.6f} → {'✅ Sempurna' if ssim >= 0.9999 else '🔶 Cukup baik'}  |  "
            f"MSE {mse:.8f} → Semakin kecil semakin baik"
        )
    except Exception as e:
        st.exception(e)
else:
    st.info("Metrik akan muncul setelah Anda melakukan embed.")

# ================== RADAR CHART PERBANDINGAN ==================
st.subheader("🕸️ Radar Chart — Perbandingan LSB vs F5")

metrics_lsb = st.session_state.metrics_lsb
metrics_f5  = st.session_state.metrics_f5

if metrics_lsb is None and metrics_f5 is None:
    st.info(
        "💡 **Cara menggunakan Radar Chart:**\n\n"
        "1. Upload gambar → pilih **LSB** → klik Embed\n"
        "2. Upload gambar yang **sama** → pilih **F5** → klik Embed\n"
        "3. Radar chart perbandingan akan otomatis muncul di sini."
    )
else:
    import plotly.graph_objects as go
    import pandas as pd

    # Normalisasi metrik ke skala 0-100 untuk radar
    # PSNR    : langsung pakai nilai dB
    # SSIM    : x100 agar skala ~100
    # MSE inv : 1/MSE dinormalisasi relatif ke nilai terbesar

    all_psnr = [m[0] for m in [metrics_lsb, metrics_f5] if m]
    all_mse  = [m[2] for m in [metrics_lsb, metrics_f5] if m]
    max_mse_inv = max([(1/m) for m in all_mse]) if all_mse else 1

    def normalize(psnr, ssim, mse):
        ssim_scaled  = ssim * 100
        mse_inv_norm = (1 / mse) / max_mse_inv * 100 if mse > 0 else 0
        return round(psnr, 4), round(ssim_scaled, 4), round(mse_inv_norm, 4)

    categories = ["PSNR (dB)", "SSIM (×100)", "1/MSE (norm ×100)"]

    fig = go.Figure()

    if metrics_lsb:
        v1, v2, v3 = normalize(*metrics_lsb)
        fig.add_trace(go.Scatterpolar(
            r=[v1, v2, v3, v1],
            theta=categories + [categories[0]],
            fill='toself',
            name='LSB',
            line=dict(color='#4C72B0', width=2.5),
            fillcolor='rgba(76, 114, 176, 0.25)'
        ))

    if metrics_f5:
        v1, v2, v3 = normalize(*metrics_f5)
        fig.add_trace(go.Scatterpolar(
            r=[v1, v2, v3, v1],
            theta=categories + [categories[0]],
            fill='toself',
            name='F5',
            line=dict(color='#C44E52', width=2.5),
            fillcolor='rgba(196, 78, 82, 0.25)'
        ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                showticklabels=True,
                tickfont=dict(size=10)
            )
        ),
        showlegend=True,
        title=dict(
            text="Perbandingan Kualitas LSB vs F5",
            x=0.5,
            font=dict(size=16, color="#333")
        ),
        legend=dict(font=dict(size=13)),
        height=500,
        margin=dict(t=80, b=40)
    )

    st.plotly_chart(fig, use_container_width=True)

    # Tabel ringkasan perbandingan
    if metrics_lsb and metrics_f5:
        st.markdown("### 📋 Tabel Ringkasan Perbandingan")

        unggul_psnr = "✅ LSB" if metrics_lsb[0] > metrics_f5[0] else ("➖ Sama" if metrics_lsb[0] == metrics_f5[0] else "✅ F5")
        unggul_ssim = "✅ LSB" if metrics_lsb[1] > metrics_f5[1] else ("➖ Sama" if metrics_lsb[1] == metrics_f5[1] else "✅ F5")
        unggul_mse  = "✅ LSB" if metrics_lsb[2] < metrics_f5[2] else ("➖ Sama" if metrics_lsb[2] == metrics_f5[2] else "✅ F5")

        df_compare = pd.DataFrame({
            "Metrik"   : ["PSNR (dB) ↑ lebih tinggi = lebih baik",
                          "SSIM ↑ lebih tinggi = lebih baik",
                          "MSE ↓ lebih kecil = lebih baik"],
            "LSB"      : [f"{metrics_lsb[0]:.4f}", f"{metrics_lsb[1]:.6f}", f"{metrics_lsb[2]:.8f}"],
            "F5"       : [f"{metrics_f5[0]:.4f}",  f"{metrics_f5[1]:.6f}",  f"{metrics_f5[2]:.8f}"],
            "Unggul"   : [unggul_psnr, unggul_ssim, unggul_mse]
        })
        st.dataframe(df_compare, use_container_width=True, hide_index=True)

        lsb_wins = sum([
            metrics_lsb[0] > metrics_f5[0],
            metrics_lsb[1] > metrics_f5[1],
            metrics_lsb[2] < metrics_f5[2],
        ])
        f5_wins = 3 - lsb_wins
        winner = "LSB" if lsb_wins >= 2 else "F5"
        st.success(f"🏆 **Kesimpulan: {winner} lebih unggul** — LSB unggul {lsb_wins}/3 metrik, F5 unggul {f5_wins}/3 metrik.")

# ------------------------ FOOTER ---------------------------
st.divider()
st.caption(
    "ℹ️ **Catatan Akademis:** LSB menggunakan library `stegano` (standar). "
    "F5 yang diimplementasikan merupakan adaptasi Matrix Encoding untuk format PNG "
    "(bukan F5 DCT domain asli yang dirancang untuk JPEG). "
    "Perbandingan dilakukan pada format yang sama (PNG) sesuai kebutuhan penelitian."
)