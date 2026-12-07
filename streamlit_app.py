"""Tampilan Streamlit untuk hasil skrip SLR & bibliometrik."""
import html
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

AKAR = Path(__file__).resolve().parent

TOPIK = ("Analisis Sentimen pada Teks Berbahasa Indonesia Menggunakan "
         "Deep Learning dan Transformer")

st.set_page_config(page_title="Biblio-Graph", page_icon="🕸️", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:#F5F7FB;color:#1E293B}
.block-container{padding-top:3.5rem;max-width:1450px}
[data-testid="stSidebar"]{background:#111C3A}
[data-testid="stSidebar"] *{color:#E8EEFF!important}
.hero{background:linear-gradient(115deg,#172554,#263D80,#4169E1);padding:28px 32px;border-radius:20px;color:white;margin-bottom:20px}
.hero small{color:#C5D5FF;font-weight:700;letter-spacing:1.5px}
.hero h1{color:white;font-size:30px;margin:8px 0}
.hero p{color:#E1E9FF;margin:0}
.metric{background:white;border:1px solid #E5EAF2;border-radius:15px;padding:17px 19px;min-height:112px}
.mlabel{color:#64748B;font-size:12px;font-weight:600}
.mvalue{color:#172554;font-size:27px;font-weight:800;margin-top:8px}
.mnote{color:#94A3B8;font-size:11px}
.panel{background:white;border:1px solid #E5EAF2;border-radius:16px;padding:13px 19px;margin-bottom:8px}
</style>
""", unsafe_allow_html=True)


# ---------- Tampilan hasil ----------
def baca(*bagian):
    berkas = AKAR.joinpath(*bagian)
    if not berkas.exists():
        return None
    try:
        return pd.read_csv(berkas)
    except Exception as e:
        st.error(f"{berkas.name} tidak bisa dibaca: {e}")
        return None


def kartu(daftar):
    for kolom, (label, nilai, catatan, ikon) in zip(st.columns(len(daftar)), daftar):
        kolom.markdown(
            f'<div class="metric"><div class="mlabel">{ikon} &nbsp;{label}</div>'
            f'<div class="mvalue">{html.escape(str(nilai))}</div>'
            f'<div class="mnote">{catatan}</div></div>', unsafe_allow_html=True)
    st.write("")


def panel(judul):
    st.markdown(f'<div class="panel"><b>{judul}</b></div>', unsafe_allow_html=True)


def bersih_doi(seri):
    return set(seri.dropna().astype(str).str.lower().str.strip()
               .str.replace(r"^https?://(dx\.)?doi\.org/", "", regex=True)) - {""}


def cek_kecocokan():
    """Peringatkan jika referensi berasal dari kumpulan artikel yang lain."""
    artikel = baca("hasil_baru", "hasil_tanpa_duplikat.csv")
    ref = baca("hasil_ekstraksi", "semua_referensi.csv")
    if artikel is None or ref is None:
        return
    sumber = bersih_doi(ref["DOI Artikel Sumber"])
    cocok = len(sumber & bersih_doi(artikel["doi"]))
    if cocok < len(sumber) / 2:
        st.warning(f"Data referensi tidak cocok dengan daftar artikel: hanya {cocok} dari "
                   f"{len(sumber)} artikel sumber yang ada di hasil_baru. Jalankan ulang "
                   "ekstraksi referensi, ko-sitasi, dan bibliographic coupling.")


def dashboard():
    st.markdown("### Ringkasan penelitian")
    artikel = baca("hasil_baru", "hasil_tanpa_duplikat.csv")
    if artikel is None:
        st.info("Belum ada hasil pencarian.")
        return
    ref = baca("hasil_ekstraksi", "semua_referensi.csv")
    cek_kecocokan()
    penulis = {n.strip() for t in artikel["authors"].dropna() for n in str(t).split(";") if n.strip()}
    tahun = pd.to_numeric(artikel["year"], errors="coerce").dropna().astype(int)
    rentang = f"{tahun.min()}–{tahun.max()}" if len(tahun) else "-"
    kartu([("Total Artikel", len(artikel), "Setelah hapus duplikat", "📄"),
           ("Penulis Tercatat", len(penulis), "Scopus hanya memberi penulis pertama", "✍️"),
           ("Total Referensi", 0 if ref is None else f"{len(ref):,}".replace(",", "."),
            "Rekaman referensi", "📚"),
           ("Tahun Publikasi", rentang, "Rentang tahun", "📅")])
    kiri, kanan = st.columns([1.4, 1])
    with kiri:
        panel("Distribusi artikel per tahun")
        per_tahun = tahun.value_counts().sort_index()
        fig = go.Figure(go.Bar(x=per_tahun.index, y=per_tahun.values, marker_color="#4169E1"))
        fig.update_layout(height=300, margin=dict(l=55, r=10, t=20, b=35),
                          paper_bgcolor="white", plot_bgcolor="white",
                          yaxis_title="Jumlah artikel")
        st.plotly_chart(fig, theme=None)
    with kanan:
        panel("Komposisi jenis dokumen")
        jenis = artikel["doc_type"].fillna("Tidak diketahui").value_counts()
        fig = go.Figure(go.Pie(labels=jenis.index, values=jenis.values, hole=.68))
        fig.update_layout(height=300, margin=dict(l=5, r=5, t=20, b=5), paper_bgcolor="white")
        st.plotly_chart(fig, theme=None)


def jaringan(tabel, kol_a, kol_b, bobot, warna):
    g = nx.Graph()
    for a, b, w in tabel[[kol_a, kol_b, bobot]].itertuples(index=False):
        g.add_edge(str(a), str(b), weight=w)
    pos = nx.spring_layout(g, seed=17, k=.8)
    ex, ey = [], []
    for a, b in g.edges:
        ex += [pos[a][0], pos[b][0], None]
        ey += [pos[a][1], pos[b][1], None]
    nomor = {n: i + 1 for i, n in enumerate(g.nodes)}
    garis = go.Scatter(x=ex, y=ey, mode="lines", hoverinfo="none",
                       line=dict(width=1, color="#CBD5E1"))
    titik = go.Scatter(
        x=[pos[n][0] for n in g], y=[pos[n][1] for n in g], mode="markers+text",
        text=[str(nomor[n]) for n in g], textposition="top center",
        customdata=[html.escape(n) for n in g], hovertemplate="<b>%{customdata}</b><extra></extra>",
        marker=dict(size=[min(10 + g.degree(n), 34) for n in g], color=warna,
                    line=dict(width=1.5, color="white")))
    fig = go.Figure([garis, titik])
    fig.update_layout(height=520, margin=dict(l=5, r=5, t=5, b=5), paper_bgcolor="white",
                      plot_bgcolor="white", showlegend=False,
                      xaxis_visible=False, yaxis_visible=False)
    st.plotly_chart(fig, theme=None)
    st.caption(f"Graf menampilkan {g.number_of_nodes()} node dan {g.number_of_edges()} edge. "
               "Arahkan kursor ke node untuk melihat judulnya.")


def halaman_jaringan(judul, folder, nama, kol_a, kol_b, bobot, warna, awal):
    st.markdown(f"### {judul}")
    cek_kecocokan()
    data = baca(folder, nama)
    if data is None or data.empty:
        st.info("Belum ada hasil. Jalankan skripnya lalu push hasilnya.")
        return
    node = pd.concat([data[kol_a], data[kol_b]]).nunique()
    maks = int(data[bobot].max())
    kartu([("Node dalam jaringan", f"{node:,}".replace(",", "."), "Yang memiliki hubungan", "📄"),
           ("Hubungan terbentuk", f"{len(data):,}".replace(",", "."), "Edge sebelum filter", "🔗"),
           ("Kekuatan maksimum", maks, bobot, "⚡")])
    minimum = st.slider("Minimum kekuatan hubungan", 1, maks, min(awal, maks),
                        key=f"min_{folder}") if maks > 1 else 1
    saring = data[data[bobot] >= minimum].sort_values(bobot, ascending=False)
    panel("Visualisasi jaringan")
    if len(saring) > 200:
        st.caption(f"Agar terbaca, graf hanya memuat 200 hubungan terkuat dari {len(saring)}.")
    jaringan(saring.head(200), kol_a, kol_b, bobot, warna)
    st.markdown("#### Pasangan dengan hubungan terkuat")
    st.dataframe(saring.head(1000), hide_index=True)
    st.download_button("⬇️ Unduh tabel CSV", saring.to_csv(index=False).encode("utf-8-sig"),
                       nama, "text/csv", on_click="ignore")


def tentang():
    st.markdown("### Tentang aplikasi")
    st.write("Aplikasi analisis bibliometrik berbasis graf dan web mining.")
    st.write("- **Bibliographic Coupling:** dua artikel terhubung bila memakai referensi yang sama.")
    st.write("- **Co-Citation:** dua referensi terhubung bila dikutip bersama oleh satu artikel.")
    st.write("- **PageRank:** peringkat website berdasarkan tautan hasil web crawling.")
    st.write("**Teknologi:** Python · Streamlit · NetworkX · Plotly · Pandas")


# ---------- Halaman ----------
def hero():
    st.markdown("""
<div class="hero"><small>BIBLIOMETRIC NETWORK ANALYSIS</small>
<h1>Analisis Bibliometrik Berbasis Graf</h1>
<p>Eksplorasi hubungan antarartikel dan referensi ilmiah melalui pendekatan jaringan bibliometrik.</p></div>
""", unsafe_allow_html=True)


def halaman_dashboard():
    hero()
    dashboard()


def halaman_coupling():
    hero()
    halaman_jaringan("🔗 Bibliographic Coupling", "hasil_bibliographic_graph",
                     "bibliographic_coupling.csv", "Artikel 1", "Artikel 2",
                     "Referensi Sama", "#4169E1", 1)


def halaman_kositasi():
    hero()
    halaman_jaringan("📖 Co-Citation", "hasil_kositasi", "hubungan_kositasi.csv",
                     "Referensi 1", "Referensi 2", "Frekuensi Ko-sitasi", "#8B5CF6", 2)


def halaman_tentang():
    hero()
    tentang()


# ---------- Navigasi (multi page, satu port) ----------
menu = st.navigation({
    "Bibliometrik": [
        st.Page(halaman_dashboard, title="Dashboard", icon="📊", default=True),
        st.Page(halaman_coupling, title="Bibliographic Coupling", icon="🔗", url_path="coupling"),
        st.Page(halaman_kositasi, title="Co-Citation", icon="📖", url_path="kositasi"),
    ],
    "Web Mining": [
        st.Page("web_mining/halaman_pagerank.py", title="PageRank", icon="🌐", url_path="pagerank"),
    ],
    "Info": [
        st.Page(halaman_tentang, title="Tentang Aplikasi", icon="ℹ️", url_path="tentang"),
    ],
})
with st.sidebar:
    st.markdown("## 🕸️ BIBLIO-GRAPH")
    st.caption("Research network explorer")
    st.markdown("**TOPIK BIBLIOMETRIK**")
    st.caption(TOPIK)
menu.run()
