
import pandas as pd
import re
from pathlib import Path

# File hasil crawling milikmu
file_input = "hasil_baru/hasil_gabungan.csv"

# Baca data
df = pd.read_csv(file_input)

print("Jumlah artikel sebelum deduplikasi:", len(df))
print("Kolom dataset:", df.columns.tolist())


# Fungsi mencari kolom berdasarkan nama
def cari_kolom(df, pilihan):
    for kolom in df.columns:
        nama = kolom.lower().strip()
        if nama in pilihan:
            return kolom
    return None


# Cari kolom DOI dan judul
kolom_doi = cari_kolom(
    df, ["doi", "document doi", "digital object identifier"]
)

kolom_judul = cari_kolom(
    df, ["title", "judul", "article title"]
)

if kolom_doi is None:
    raise ValueError("Kolom DOI tidak ditemukan!")

if kolom_judul is None:
    raise ValueError("Kolom judul tidak ditemukan!")


# Normalisasi DOI
def normalisasi_doi(doi):
    if pd.isna(doi):
        return ""

    doi = str(doi).lower().strip()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
    doi = doi.replace("doi:", "").strip()

    return doi


# Normalisasi judul
def normalisasi_judul(judul):
    if pd.isna(judul):
        return ""

    judul = str(judul).lower().strip()
    judul = re.sub(r"[^\w\s]", "", judul)
    judul = re.sub(r"\s+", " ", judul)

    return judul


# Buat kolom bantu untuk membandingkan DOI dan judul
df["_doi_normal"] = df[kolom_doi].apply(normalisasi_doi)
df["_judul_normal"] = df[kolom_judul].apply(normalisasi_judul)


# Hapus duplikat berdasarkan DOI terlebih dahulu
df = df.drop_duplicates(
    subset="_doi_normal",
    keep="first"
)

# Hapus duplikat berdasarkan judul
# Ini juga membantu menemukan artikel yang DOI-nya kosong
df = df.drop_duplicates(
    subset="_judul_normal",
    keep="first"
)


# Hapus kolom bantu
df = df.drop(columns=["_doi_normal", "_judul_normal"])

# Simpan hasil
folder_output = Path("hasil_baru")
folder_output.mkdir(exist_ok=True)

file_output = folder_output / "hasil_tanpa_duplikat.csv"
df.to_csv(file_output, index=False, encoding="utf-8-sig")

print("Jumlah artikel setelah deduplikasi:", len(df))
print("Jumlah duplikat yang dihapus:", 
      pd.read_csv(file_input).shape[0] - len(df))
print("Hasil disimpan di:", file_output)
