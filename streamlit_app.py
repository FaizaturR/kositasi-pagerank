"""Tampilan Streamlit untuk skrip SLR. Skrip asli dijalankan apa adanya.

Letakkan file ini satu folder dengan jalankan.py, slr_fetch.py, dan skrip lainnya.
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import streamlit as st

AKAR = Path(__file__).resolve().parent
FOLDER_DATA = ["hasil_baru", "hasil_slr", "hasil_ekstraksi",
               "hasil_kositasi", "hasil_bibliographic_graph"]

st.set_page_config(page_title="SLR & Bibliometrik", page_icon="📚", layout="wide")


def folder_kerja():
    """Salinan proyek per pengguna, karena skrip menulis ke folder relatif."""
    if "folder" not in st.session_state:
        tujuan = Path(tempfile.mkdtemp(prefix="slr_"))
        for skrip in AKAR.glob("*.py"):
            shutil.copy(skrip, tujuan)
        for nama in FOLDER_DATA:
            if (AKAR / nama).is_dir():
                shutil.copytree(AKAR / nama, tujuan / nama)
        st.session_state.folder = str(tujuan)
    return Path(st.session_state.folder)


def jalankan(skrip):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "MPLBACKEND": "Agg"}
    kotak, log = st.empty(), []
    with st.spinner(f"Menjalankan {skrip} ..."):
        proses = subprocess.Popen(
            [sys.executable, "-u", skrip], cwd=folder_kerja(), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace")
        for baris in proses.stdout:
            log.append(baris.rstrip())
            kotak.code("\n".join(log[-25:]))
        proses.wait()
    # slr_fetch mencetak galat tanpa selalu mengembalikan kode gagal, jadi log tetap ditampilkan
    if proses.returncode == 0:
        st.success("Proses selesai. Periksa log untuk pesan galat.")
    else:
        st.error("Proses gagal. Periksa log di atas.")


def tampilkan_hasil(nama_folder):
    folder = folder_kerja() / nama_folder
    berkas = sorted(f for f in folder.glob("*") if f.is_file()) if folder.is_dir() else []
    if not berkas:
        st.info(f"Belum ada file di {nama_folder}/")
        return
    st.subheader(f"Isi folder {nama_folder}/")
    for f in berkas:
        kiri, kanan = st.columns([4, 1])
        kiri.write(f"{f.name} ({f.stat().st_size / 1024:,.0f} KB)")
        kanan.download_button("Unduh", f.read_bytes(), f.name,
                              key=f"{nama_folder}/{f.name}", on_click="ignore")
    for f in berkas:
        if f.suffix == ".png":
            st.image(str(f))
        elif f.suffix == ".html":
            if st.checkbox(f"Tampilkan {f.name} (graf besar bisa berat)", key=f"lihat_{f.name}"):
                st.iframe(f.read_text(encoding="utf-8"), height=820)


def pakai_hasil_terbaru():
    """Skrip unduh/ekstraksi membaca hasil_slr/, sedangkan pencarian menulis ke hasil_baru/."""
    asal = folder_kerja() / "hasil_baru" / "hasil_tanpa_duplikat.csv"
    if st.button("Pakai hasil pencarian terbaru (salin dari hasil_baru ke hasil_slr)",
                 disabled=not asal.exists()):
        (folder_kerja() / "hasil_slr").mkdir(exist_ok=True)
        shutil.copy(asal, folder_kerja() / "hasil_slr" / asal.name)
        st.success("Disalin.")


# ---------- Halaman ----------
def pencarian():
    st.header("1. Pencarian artikel")
    berkas = folder_kerja() / "kueri.py"
    isi = st.text_area("Kueri (kueri.py)", berkas.read_text(encoding="utf-8"), height=420)
    st.caption("kueri.py adalah kode Python. Perubahan hanya berlaku di sesi ini.")
    if st.button("Jalankan jalankan.py", type="primary"):
        # Hanya pemilik (yang tahu sandi) boleh menjalankan kueri yang diubah
        if isi.replace("\r\n", "\n") != berkas.read_text(encoding="utf-8"):
            try:
                sandi = st.secrets.get("SANDI_EDIT", "")
            except Exception:
                sandi = ""
            if not sandi or st.session_state.get("sandi") != sandi:
                st.error("Untuk menjalankan kueri yang diubah, isi SANDI_EDIT di Secrets "
                         "lalu ketik sandinya di bawah.")
                return
            berkas.write_text(isi, encoding="utf-8")
        jalankan("jalankan.py")
    st.text_input("Sandi edit kueri", type="password", key="sandi")
    tampilkan_hasil("hasil_baru")


def duplikat():
    st.header("2. Hapus duplikat")
    if st.button("Jalankan hapus_duplikat.py", type="primary"):
        jalankan("hapus_duplikat.py")
    tampilkan_hasil("hasil_baru")


def unduh_pdf():
    st.header("3. Unduh PDF")
    pakai_hasil_terbaru()
    if st.button("Jalankan download_pdf.py", type="primary"):
        jalankan("download_pdf.py")
    laporan = folder_kerja() / "laporan_download_pdf.csv"
    if laporan.exists():
        st.download_button("Unduh laporan", laporan.read_bytes(), laporan.name,
                           on_click="ignore")
    pdf = sorted((folder_kerja() / "pdf_artikel").glob("*.pdf"))
    if pdf:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for f in pdf:
                z.write(f, f.name)
        st.download_button(f"Unduh {len(pdf)} PDF (zip)", buf.getvalue(),
                           "pdf_artikel.zip", on_click="ignore")


def referensi():
    st.header("4. Ekstraksi referensi")
    pakai_hasil_terbaru()
    if st.button("Jalankan ekstrak_referensi.py", type="primary"):
        jalankan("ekstrak_referensi.py")
    tampilkan_hasil("hasil_ekstraksi")


def kositasi():
    st.header("5. Analisis ko-sitasi")
    if st.button("Jalankan analisis_kositasi.py", type="primary"):
        jalankan("analisis_kositasi.py")
    tampilkan_hasil("hasil_kositasi")


def coupling():
    st.header("6. Bibliographic coupling")
    if st.button("Jalankan bibliographic_graph.py", type="primary"):
        jalankan("bibliographic_graph.py")
    tampilkan_hasil("hasil_bibliographic_graph")


st.navigation([
    st.Page(pencarian, title="1. Pencarian", default=True),
    st.Page(duplikat, title="2. Hapus duplikat"),
    st.Page(unduh_pdf, title="3. Unduh PDF"),
    st.Page(referensi, title="4. Ekstraksi referensi"),
    st.Page(kositasi, title="5. Ko-sitasi"),
    st.Page(coupling, title="6. Bibliographic coupling"),
]).run()
