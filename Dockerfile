# Image dasar Python
FROM python:3.12-slim

# Folder kerja di dalam container
WORKDIR /app

# Pasang library lebih dulu agar build berikutnya memakai cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin seluruh project
COPY . .

# Port Streamlit di dalam container
EXPOSE 5000

# Perintah untuk menjalankan aplikasi
CMD ["streamlit", "run", "streamlit_app.py", "--server.port=5000", "--server.address=0.0.0.0", "--server.headless=true"]
