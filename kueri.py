# =============================================================================
# kueri.py — Kueri pencarian SLR (dibaca otomatis oleh slr_fetch.py)
# Tulis kueri seperti biasa: tanda kutip ganda di dalam kueri TIDAK perlu di-escape.
# Setiap baris diapit tanda kutip tunggal '...', dan baris-baris itu otomatis tersambung.
# Jangan lupa spasi di akhir baris (sebelum tanda kutip penutup) agar kata tidak menempel.
# =============================================================================

TAHUN_MULAI = 2016
TAHUN_AKHIR = 2026

# --- Scopus (LIMIT-TO tidak berlaku di API; pakai DOCTYPE() dan LANGUAGE()) ---



SCOPUS = (
    'TITLE-ABS-KEY(('
    '"sentiment analysis" OR "opinion mining" '
    'OR "sentiment classification")) '
    'AND TITLE-ABS-KEY(('
    '"Indonesian language" OR "Bahasa Indonesia" '
    'OR "Indonesian text" OR "Indonesian social media")) '
    'AND TITLE-ABS-KEY(('
    'Transformer OR BERT OR IndoBERT '
    'OR "deep learning" OR LSTM '
    'OR "neural network")) '
    'AND TITLE-ABS-KEY(('
    '"positive sentiment" OR "negative sentiment" '
    'OR "neutral sentiment" OR "polarity classification")) '
    'AND TITLE-ABS-KEY(('
    'Accuracy OR Precision OR Recall '
    'OR "F1-Score" OR "model performance" '
    'OR "comparative evaluation")) '
    'AND (DOCTYPE(ar) OR DOCTYPE(cp)) '
    'AND LANGUAGE(english)'
)




# --- Web of Science (TS = Topic) ---

WOS = (
    'TS=(('
    '"sentiment analysis" OR "opinion mining" '
    'OR "sentiment classification") '
    'AND ("Indonesian language" OR "Bahasa Indonesia" '
    'OR "Indonesian text" OR "Indonesian social media") '
    'AND (Transformer OR BERT OR IndoBERT '
    'OR "deep learning" OR LSTM '
    'OR "neural network") '
    'AND ("positive sentiment" OR "negative sentiment" '
    'OR "neutral sentiment" OR "polarity classification") '
    'AND ("Accuracy" OR "Precision" OR "Recall" '
    'OR "F1-Score" OR "model performance" '
    'OR "comparative evaluation")) '
    'AND (DOCTYPE(ar) OR DOCTYPE(cp)) '
    'AND LANGUAGE(english)'
)


# --- ScienceDirect: field "title" (judul) AND "qs" (isi lengkap), masing-masing maks 250 karakter.
#     Boleh lebih dari satu kueri: tambahkan {...} baru di dalam daftar.

SCIENCEDIRECT = [
    {
        "title": (
            '"sentiment analysis" OR "opinion mining" '
            'OR "sentiment classification"'
        ),
        "qs": (
            '"Indonesian language" OR "Bahasa Indonesia" '
            'OR "Indonesian text" OR "Indonesian social media" '
            'OR "deep learning" '
            'OR CNN OR GAN OR Transformer'
        ),
    },
    {
        "title": (
            '"sentiment analysis" OR "opinion mining" '
            'OR "sentiment classification"'
        ),
        "qs": (
            '"Indonesian language" OR "Bahasa Indonesia" '
            'OR "Indonesian text" OR "Indonesian social media" '
            'OR "deep learning" '
            'OR CNN OR GAN OR Transformer'
        ),
    },
    {
        "title": (
            '"sentiment analysis" OR "opinion mining" '
            'OR "sentiment classification"'
            'OR "crop type mapping"'
        ),
        "qs": (
            '"classification accuracy" OR "Overall Accuracy" '
            'OR "F1-Score" OR "Kappa coefficient" '
            'OR "performance improvement"'
        ),
    },
]

