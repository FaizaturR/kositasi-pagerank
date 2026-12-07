
import pandas as pd
import networkx as nx
import re
from itertools import combinations
from pathlib import Path
from pyvis.network import Network
import matplotlib.pyplot as plt

# ==================================
# 1. MEMBACA DATA
# ==================================

file_input = "hasil_ekstraksi/semua_referensi.csv"

df = pd.read_csv(file_input)

print("Total data referensi:", len(df))


# ==================================
# 2. NORMALISASI REFERENSI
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
# 3. MENGELOMPOKKAN REFERENSI
# BERDASARKAN ARTIKEL UTAMA
# ==================================

referensi_per_artikel = {}
informasi_referensi = {}

for _, row in df.iterrows():

    artikel = row["DOI Artikel Sumber"]
    nama_artikel = row["Artikel Sumber"]

    if pd.isna(artikel) or not str(artikel).strip():
        artikel = normalisasi_judul(nama_artikel)
    else:
        artikel = normalisasi_doi(artikel)

    doi_ref = normalisasi_doi(row["DOI Referensi"])
    judul_ref = normalisasi_judul(row["Judul Referensi"])

    if doi_ref:
        id_ref = "doi:" + doi_ref
    elif judul_ref:
        id_ref = "title:" + judul_ref
    else:
        continue

    if artikel not in referensi_per_artikel:
        referensi_per_artikel[artikel] = set()

    referensi_per_artikel[artikel].add(id_ref)

    informasi_referensi[id_ref] = {
        "judul": row["Judul Referensi"],
        "penulis": row["Penulis Referensi"],
        "tahun": row["Tahun"],
        "doi": row["DOI Referensi"]
    }


# ==================================
# 4. MEMBANGUN JARINGAN KO-SITASI
# ==================================

G = nx.Graph()

for referensi in informasi_referensi:

    info = informasi_referensi[referensi]

    G.add_node(
        referensi,
        label=str(info["judul"])[:40],
        title=str(info["judul"])
    )


# Setiap artikel utama menyumbang
# pasangan referensi yang dikutip bersama

for artikel, daftar_ref in referensi_per_artikel.items():

    pasangan = combinations(sorted(daftar_ref), 2)

    for ref_a, ref_b in pasangan:

        if G.has_edge(ref_a, ref_b):
            G[ref_a][ref_b]["weight"] += 1
        else:
            G.add_edge(
                ref_a,
                ref_b,
                weight=1
            )


# ==================================
# 5. INFORMASI HASIL
# ==================================

print("\n===== HASIL ANALISIS KO-SITASI =====")

print("Jumlah referensi:", G.number_of_nodes())
print("Jumlah hubungan:", G.number_of_edges())

if G.number_of_edges() > 0:

    print(
        "Rata-rata frekuensi ko-sitasi:",
        round(
            sum(
                d["weight"]
                for _, _, d in G.edges(data=True)
            ) / G.number_of_edges(),
            2
        )
    )


# ==================================
# 6. MENYIMPAN DATA KO-SITASI
# ==================================

folder = Path("hasil_kositasi")
folder.mkdir(exist_ok=True)

hasil_edge = []

for a, b, data in G.edges(data=True):

    hasil_edge.append({
        "Referensi 1": informasi_referensi[a]["judul"],
        "Referensi 2": informasi_referensi[b]["judul"],
        "Frekuensi Ko-sitasi": data["weight"]
    })

pd.DataFrame(hasil_edge).to_csv(
    folder / "hubungan_kositasi.csv",
    index=False,
    encoding="utf-8-sig"
)


# ==================================
# 7. GRAPH INTERAKTIF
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
        title=f"Ko-sitasi: {data['weight']}",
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
    }
  },
  "physics": {
    "enabled": true,
    "barnesHut": {
      "gravitationalConstant": -5000,
      "springLength": 180
    }
  },
  "interaction": {
    "hover": true,
    "navigationButtons": true
  }
}
""")

net.save_graph(
    str(folder / "graph_kositasi.html")
)


# ==================================
# 8. GRAPH PNG
# ==================================

plt.figure(figsize=(16, 12))

pos = nx.spring_layout(
    G,
    seed=42,
    weight="weight"
)

nx.draw_networkx_nodes(
    G, pos,
    node_size=250
)

nx.draw_networkx_edges(
    G, pos,
    width=[
        min(data["weight"], 5)
        for _, _, data in G.edges(data=True)
    ],
    alpha=0.5
)

labels = {
    node: str(informasi_referensi[node]["judul"])[:20]
    for node in G.nodes()
}

nx.draw_networkx_labels(
    G, pos,
    labels=labels,
    font_size=5
)

plt.title("Co-Citation Network - NLP")
plt.axis("off")
plt.tight_layout()

plt.savefig(
    folder / "graph_kositasi.png",
    dpi=300
)

plt.close()

print("\nAnalisis ko-sitasi selesai!")
print("Hasil tersimpan di:", folder)
