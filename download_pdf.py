
import pandas as pd
import requests
import re
import time
from pathlib import Path
from urllib.parse import quote

# =========================
# PENGATURAN
# =========================

FILE_CSV = "hasil_baru/hasil_tanpa_duplikat.csv"
FOLDER_PDF = Path("pdf_artikel")

# Ganti dengan email kamu
EMAIL = "230411100026@student.trunojoyo.ac.id"

FOLDER_PDF.mkdir(exist_ok=True)

df = pd.read_csv(FILE_CSV)

# Cari kolom DOI dan judul
def cari_kolom(df, pilihan):
    for kolom in df.columns:
        if kolom.lower().strip() in pilihan:
            return kolom
    return None

kolom_doi = cari_kolom(
    df, ["doi", "document doi", "digital object identifier"]
)

kolom_judul = cari_kolom(
    df, ["title", "judul", "article title"]
)

if kolom_doi is None:
    raise ValueError("Kolom DOI tidak ditemukan")

if kolom_judul is None:
    raise ValueError("Kolom judul tidak ditemukan")


# =========================
# FUNGSI BANTU
# =========================

def bersihkan_doi(doi):
    if pd.isna(doi):
        return ""

    doi = str(doi).strip()
    doi = re.sub(
        r"^https?://(dx\.)?doi\.org/",
        "",
        doi,
        flags=re.IGNORECASE
    )
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.IGNORECASE)

    return doi.strip()


def nama_file(judul):
    judul = str(judul)
    judul = re.sub(r'[<>:"/\\|?*]', "", judul)
    judul = re.sub(r"\s+", " ", judul).strip()

    return judul[:120] or "artikel"


def cari_url_pdf(doi):
    url_api = (
        f"https://api.unpaywall.org/v2/"
        f"{quote(doi, safe='/')}?email={EMAIL}"
    )

    response = requests.get(url_api, timeout=30)

    if response.status_code != 200:
        return None

    data = response.json()

    # Lokasi OA terbaik
    best = data.get("best_oa_location") or {}

    if best.get("url_for_pdf"):
        return best["url_for_pdf"]

    # Coba lokasi OA lainnya
    for lokasi in data.get("oa_locations", []):
        if lokasi.get("url_for_pdf"):
            return lokasi["url_for_pdf"]

    return None


def download_pdf(url, path):
    response = requests.get(
        url,
        timeout=60,
        allow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    if response.status_code != 200:
        return False

    # Pastikan file benar-benar PDF
    if not response.content.startswith(b"%PDF"):
        return False

    path.write_bytes(response.content)
    return True


# =========================
# PROSES DOWNLOAD
# =========================

laporan = []

for nomor, row in df.iterrows():
    doi = bersihkan_doi(row[kolom_doi])
    judul = row[kolom_judul]

    status = ""
    file_pdf = ""

    print(f"\n[{nomor + 1}/{len(df)}] {judul}")

    if not doi:
        status = "DOI kosong"
    else:
        try:
            url_pdf = cari_url_pdf(doi)

            if not url_pdf:
                status = "PDF OA tidak ditemukan"
            else:
                nama = nama_file(judul) + ".pdf"
                path_pdf = FOLDER_PDF / nama

                # Jika nama file sudah ada, beri nomor
                tambahan = 1
                while path_pdf.exists():
                    path_pdf = FOLDER_PDF / (
                        nama_file(judul) + f"_{tambahan}.pdf"
                    )
                    tambahan += 1

                berhasil = download_pdf(url_pdf, path_pdf)

                if berhasil:
                    status = "Berhasil"
                    file_pdf = str(path_pdf)
                    print("PDF berhasil diunduh")
                else:
                    status = "Link tersedia, tetapi gagal download"

        except Exception as e:
            status = f"Error: {str(e)[:150]}"

    laporan.append({
        "Title": judul,
        "DOI": doi,
        "Status": status,
        "File PDF": file_pdf
    })

    time.sleep(1)


# =========================
# SIMPAN LAPORAN
# =========================

hasil = pd.DataFrame(laporan)

hasil.to_csv(
    "laporan_download_pdf.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n===== SELESAI =====")
print("Total artikel:", len(hasil))
print("Berhasil:", (hasil["Status"] == "Berhasil").sum())
print("Laporan: laporan_download_pdf.csv")
print("Folder PDF:", FOLDER_PDF)
