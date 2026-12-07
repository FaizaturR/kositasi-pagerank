
import pandas as pd
import networkx as nx
import re
from pathlib import Path
from itertools import combinations
from pyvis.network import Network
import matplotlib.pyplot as plt

# ==================================
# 1. MEMBACA DATA HASIL EKSTRAKSI
# ==================================

file_input = "hasil_ekstraksi/semua_referensi.csv"

df = pd.read_csv(file_input)

print("Total referensi:", len(df))
print("Kolom:", df.columns.tolist())


# ==================================
# 2. NORMALISASI IDENTITAS REFERENSI
# ==================================

def normalisasi_doi(doi):
    if pd.isna(doi) or not str(doi).strip():
        return ""

    doi = str(doi).lower().strip()
    doi = re.sub(
        r"^https?://(dx\.)?doi\.org/", "", doi
    )
    doi = re.sub(r"^doi:\s*", "", doi)

    return doi


def normalisasi_judul(judul):
    if pd.isna(judul):
        return ""

    judul = str(judul).lower().strip()
    judul = re.sub(r"[^\w\s]", "", judul)
    judul = re.sub(r"\s+", " ", judul)

    return judul


# ==================================
# 3. MEMBUAT DAFTAR REFERENSI
# ==================================

referensi_per_artikel = {}

judul_artikel = {}

for _, row in df.iterrows():

    sumber = row["DOI Artikel Sumber"]
    nama_sumber = row["Artikel Sumber"]

    if pd.isna(sumber) or not str(sumber).strip():
        sumber = normalisasi_judul(nama_sumber)
    else:
        sumber = normalisasi_doi(sumber)

    doi_ref = normalisasi_doi(row["DOI Referensi"])
    judul_ref = normalisasi_judul(row["Judul Referensi"])

    # Gunakan DOI jika tersedia
    if doi_ref:
        id_ref = "doi:" + doi_ref
    elif judul_ref:
        id_ref = "title:" + judul_ref
    else:
        continue

    if sumber not in referensi_per_artikel:
        referensi_per_artikel[sumber] = set()
        judul_artikel[sumber] = nama_sumber

    referensi_per_artikel[sumber].add(id_ref)


# ==================================
# 4. MEMBANGUN BIBLIOGRAPHIC COUPLING
# ==================================

G = nx.Graph()

# Tambahkan seluruh artikel utama
for artikel, judul in judul_artikel.items():

    G.add_node(
        artikel,
        label=str(judul)[:40],
        title=str(judul)
    )

# Bandingkan semua pasangan artikel
for artikel_a, artikel_b in combinations(
    referensi_per_artikel.keys(), 2
):

    ref_a = referensi_per_artikel[artikel_a]
    ref_b = referensi_per_artikel[artikel_b]

    # Hitung referensi yang sama
    referensi_sama = ref_a.intersection(ref_b)

    if len(referensi_sama) > 0:

        G.add_edge(
            artikel_a,
            artikel_b,
            weight=len(referensi_sama),
            title=f"{len(referensi_sama)} referensi sama"
        )


# ==================================
# 5. INFORMASI GRAPH
# ==================================

print("\n===== HASIL BIBLIOGRAPHIC COUPLING =====")

print("Jumlah artikel:", G.number_of_nodes())
print("Jumlah hubungan:", G.number_of_edges())

if G.number_of_edges() > 0:
    print(
        "Rata-rata bobot hubungan:",
        round(
            sum(
                d["weight"]
                for _, _, d in G.edges(data=True)
            ) / G.number_of_edges(),
            2
        )
    )

# ==================================
# 6. SIMPAN DATA HUBUNGAN
# ==================================

folder = Path("hasil_bibliographic_graph")
folder.mkdir(exist_ok=True)

edges = pd.DataFrame([
    {
        "Artikel 1": judul_artikel[a],
        "Artikel 2": judul_artikel[b],
        "Referensi Sama": data["weight"]
    }
    for a, b, data in G.edges(data=True)
])

edges.to_csv(
    folder / "bibliographic_coupling.csv",
    index=False,
    encoding="utf-8-sig"
)


# ==================================
# 7. MEMBUAT GRAPH INTERAKTIF
# ==================================

net = Network(
    height="800px",
    width="100%",
    directed=False,
    bgcolor="#ffffff",
    font_color="#222222"
)

for node, data in G.nodes(data=True):

    net.add_node(
        node,
        label=data["label"],
        title=data["title"],
        size=15
    )

for a, b, data in G.edges(data=True):

    net.add_edge(
        a,
        b,
        value=data["weight"],
        title=f"{data['weight']} referensi sama",
        width=min(data["weight"], 10)
    )

net.set_options("""
{
  "nodes": {
    "shape": "dot",
    "font": {
      "size": 10
    }
  },
  "edges": {
    "smooth": {
      "type": "continuous"
    },
    "color": {
      "opacity": 0.5
    }
  },
  "physics": {
    "enabled": true,
    "barnesHut": {
      "gravitationalConstant": -5000,
      "springLength": 200
    }
  },
  "interaction": {
    "hover": true,
    "navigationButtons": true
  }
}
""")

net.save_graph(
    str(folder / "bibliographic_coupling.html")
)


# ==================================
# 8. MEMBUAT GRAPH PNG
# ==================================

plt.figure(figsize=(16, 12))

pos = nx.spring_layout(
    G,
    seed=42,
    weight="weight"
)

nx.draw_networkx_nodes(
    G, pos,
    node_size=350
)

nx.draw_networkx_edges(
    G, pos,
    width=[
        min(data["weight"], 5)
        for _, _, data in G.edges(data=True)
    ],
    alpha=0.5
)

nx.draw_networkx_labels(
    G, pos,
    labels={
        node: str(judul_artikel[node])[:20]
        for node in G.nodes()
    },
    font_size=6
)

plt.title("Bibliographic Coupling Network - NLP")
plt.axis("off")
plt.tight_layout()

plt.savefig(
    folder / "bibliographic_coupling.png",
    dpi=300
)

plt.close()

print("\nGraph berhasil dibuat!")
print("Folder hasil:", folder)
