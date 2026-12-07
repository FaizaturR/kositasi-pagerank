
import pandas as pd
import requests
import time
from pathlib import Path
from urllib.parse import quote

FILE_INPUT = "hasil_baru/hasil_tanpa_duplikat.csv"

FOLDER_OUTPUT = Path("hasil_ekstraksi")
FOLDER_OUTPUT.mkdir(exist_ok=True)

df = pd.read_csv(FILE_INPUT)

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

if kolom_doi is None or kolom_judul is None:
    raise ValueError("Kolom DOI atau judul tidak ditemukan")

referensi = []
laporan = []

for nomor, row in df.iterrows():

    judul_artikel = row[kolom_judul]
    doi = row[kolom_doi]

    if pd.isna(doi) or not str(doi).strip():
        laporan.append({
            "Judul Artikel": judul_artikel,
            "DOI": "",
            "Jumlah Referensi": 0,
            "Status": "DOI kosong"
        })
        continue

    doi = str(doi).strip()
    doi = doi.replace("https://doi.org/", "")
    doi = doi.replace("http://doi.org/", "")

    print(f"\nMemproses {nomor + 1}/{len(df)}")
    print(judul_artikel)

    try:
        url = (
            "https://api.openalex.org/works/"
            + quote("https://doi.org/" + doi, safe=":/")
        )

        response = requests.get(url, timeout=30)

        if response.status_code != 200:
            laporan.append({
                "Judul Artikel": judul_artikel,
                "DOI": doi,
                "Jumlah Referensi": 0,
                "Status": f"HTTP {response.status_code}"
            })
            continue

        data = response.json()
        daftar = data.get("referenced_works", [])

        jumlah = 0

        for ref_id in daftar:

            ref_url = f"https://api.openalex.org/works/{ref_id}"
            ref_response = requests.get(ref_url, timeout=30)

            if ref_response.status_code != 200:
                continue

            ref = ref_response.json()

            penulis = [
                a.get("author", {}).get("display_name", "")
                for a in ref.get("authorships", [])
            ]

            referensi.append({
                "Artikel Sumber": judul_artikel,
                "DOI Artikel Sumber": doi,
                "Judul Referensi": ref.get("title"),
                "Penulis Referensi": "; ".join(penulis),
                "Tahun": ref.get("publication_year"),
                "DOI Referensi": ref.get("doi"),
                "OpenAlex ID": ref_id
            })

            jumlah += 1

            time.sleep(0.1)

        laporan.append({
            "Judul Artikel": judul_artikel,
            "DOI": doi,
            "Jumlah Referensi": jumlah,
            "Status": (
                "Berhasil" if jumlah > 0
                else "Referensi tidak tersedia"
            )
        })

        print("Referensi ditemukan:", jumlah)

    except Exception as e:
        laporan.append({
            "Judul Artikel": judul_artikel,
            "DOI": doi,
            "Jumlah Referensi": 0,
            "Status": f"Error: {str(e)}"
        })

# Simpan seluruh referensi
pd.DataFrame(referensi).to_csv(
    FOLDER_OUTPUT / "semua_referensi.csv",
    index=False,
    encoding="utf-8-sig"
)

# Simpan laporan setiap artikel
pd.DataFrame(laporan).to_csv(
    FOLDER_OUTPUT / "laporan_ekstraksi.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n===== SELESAI =====")
print("Artikel diproses:", len(df))
print("Total referensi ditemukan:", len(referensi))
print("Hasil disimpan di:", FOLDER_OUTPUT)
