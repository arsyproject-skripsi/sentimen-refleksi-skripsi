from flask import Flask, render_template, request
import mysql.connector
import random
import re
from transformers import pipeline
from datetime import datetime

app = Flask(__name__)

# =========================
# MODEL
# =========================
classifier = pipeline(
    "sentiment-analysis",
    model="w11wo/indonesian-roberta-base-sentiment-classifier"
)

# =========================
# DATABASE
# =========================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="db_analisis_sentimen_mahasiswa"
)

cursor = db.cursor(dictionary=True)

# =========================
# SLANG
# =========================
slang_dict = {
    "gk": "tidak","ga": "tidak","nggak": "tidak","ngga": "tidak",
    "gw": "saya","gue": "saya","gua": "saya",
    "lu": "kamu","lo": "kamu",
    "yg": "yang","dgn": "dengan",
    "krn": "karena","dr": "dari",
    "bgt": "banget","cape": "capek","capeek": "capek"
}

# =========================
# PREPROCESS
# =========================
def preprocessing_lengkap(teks):
    teks = teks.lower()
    teks = re.sub(r'[^a-z\s]', '', teks)
    teks = re.sub(r'([aiueo])\1+', r'\1', teks)

    kata = teks.split()
    teks = " ".join([slang_dict.get(k, k) for k in kata])
    return teks

# =========================
# KONVERSI SKOR
# =========================
def sentimen_ke_skor(sentimen):
    if sentimen == "Positif":
        return 1
    elif sentimen == "Negatif":
        return -1
    else:
        return 0

# =========================
# SOLUSI
# =========================
def get_solusi(sentimen):
    solusi_dict = {
        "Positif": [
            "Pertahankan kebiasaan positif yang sudah kamu lakukan agar tetap konsisten.",
            "Terus lakukan aktivitas yang membuatmu bahagia dan produktif.",
            "Bagikan energi positifmu kepada orang di sekitarmu.",
            "Tetap jaga keseimbangan antara aktivitas dan istirahat.",
            "Apresiasi diri sendiri atas pencapaian hari ini."
        ],
        "Netral": [
            "Coba luangkan waktu untuk refleksi diri agar lebih memahami kondisi emosimu.",
            "Atur kembali jadwal harian agar aktivitas lebih terarah.",
            "Tambahkan aktivitas yang kamu sukai agar hari lebih bermakna.",
            "Jaga keseimbangan antara belajar, istirahat, dan hiburan.",
            "Gunakan waktu luang untuk kegiatan bermanfaat seperti olahraga ringan."
        ],
        "Negatif": [
            "Cobalah istirahat sejenak untuk menenangkan pikiran.",
            "Ceritakan perasaanmu kepada orang terpercaya agar tidak dipendam.",
            "Lakukan relaksasi seperti mendengarkan musik atau berjalan santai.",
            "Selesaikan tugas secara bertahap agar tidak terasa berat.",
            "Tarik napas dalam dan lakukan teknik pernapasan untuk mengurangi stres.",
            "Ingat bahwa perasaan ini bersifat sementara dan akan berlalu."
        ]
    }
    return random.choice(solusi_dict[sentimen])

# =========================
# INDEX
# =========================
@app.route('/')
def index():
    return render_template('index.html')

# =========================
# SUBMIT
# =========================
@app.route('/submit', methods=['POST'])
def submit():

    kode = request.form['kode']
    tanggal = request.form['tanggal']
    isi = request.form['isi']

    isi_bersih = preprocessing_lengkap(isi)
    hasil = classifier(isi_bersih)[0]

    sentimen = {
        "positive": "Positif",
        "negative": "Negatif"
    }.get(hasil['label'], "Netral")

    solusi = get_solusi(sentimen)

    cursor.execute("""
        INSERT INTO refleksi_mahasiswa
        (kode_responden, tanggal, isi_refleksi, sentimen, skor, solusi)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, (kode, tanggal, isi_bersih, sentimen, float(hasil['score']), solusi))

    db.commit()

    return render_template('success.html')

# =========================
# DASHBOARD
# =========================
@app.route('/dashboard')
def dashboard():

    kode = request.args.get('kode')
    minggu = request.args.get('minggu')

    filter_query = "WHERE 1=1"
    params = []

    if kode:
        filter_query += " AND kode_responden = %s"
        params.append(kode)

    minggu_map = {
        "9": (1,7),
        "10": (8,14),
        "11": (15,21),
        "12": (22,31)
    }

    if minggu:
        if minggu == "bulan":
            filter_query += " AND MONTH(tanggal) = 3"
        elif minggu in minggu_map:
            start, end = minggu_map[minggu]
            filter_query += " AND DAY(tanggal) BETWEEN %s AND %s"
            params.extend([start, end])

    # ================= RANGE HARI (FIX)
    range_hari = list(range(1,32))
    if minggu in minggu_map:
        start, end = minggu_map[minggu]
        range_hari = list(range(start, end+1))

    # ================= TOTAL
    cursor.execute(f"SELECT COUNT(*) as total FROM refleksi_mahasiswa {filter_query}", params)
    total_refleksi = int(cursor.fetchone()['total'])

    # ================= DISTRIBUSI
    cursor.execute(f"""
        SELECT sentimen, COUNT(*) as jumlah
        FROM refleksi_mahasiswa
        {filter_query}
        GROUP BY sentimen
    """, params)

    total = {"Positif":0,"Negatif":0,"Netral":0}
    for row in cursor.fetchall():
        total[row['sentimen']] = int(row['jumlah'])

    # ================= HARIAN
    cursor.execute(f"SELECT tanggal, sentimen FROM refleksi_mahasiswa {filter_query}", params)
    data = cursor.fetchall()

    harian_dict = {str(i): 0 for i in range(1,32)}
    skor_list = []

    for row in data:
        try:
            tanggal = row['tanggal']
            if isinstance(tanggal, str):
                tanggal = datetime.strptime(tanggal, "%Y-%m-%d")

            hari = str(tanggal.day)
            skor = sentimen_ke_skor(row['sentimen'])

            harian_dict[hari] = skor
            skor_list.append(skor)

        except:
            continue

    # ================= INSIGHT
    insight = ""

    if skor_list:
        avg_skor = sum(skor_list) / len(skor_list)

        if avg_skor > 0:
            insight = "Secara umum kondisi emosional mahasiswa cenderung positif."
        elif avg_skor < 0:
            insight = "Secara umum mahasiswa cenderung mengalami tekanan emosional."
        else:
            insight = "Kondisi emosional mahasiswa cenderung stabil."

    # ================= LIST MAHASISWA
    cursor.execute("SELECT DISTINCT kode_responden FROM refleksi_mahasiswa")
    list_kode = [row['kode_responden'] for row in cursor.fetchall()]

    # ================= DATA DETAIL (🔥 FIX JSON)
    cursor.execute(f"""
        SELECT 
            kode_responden,
            tanggal,
            sentimen,
            skor,
            solusi
        FROM refleksi_mahasiswa
        {filter_query}
        ORDER BY tanggal ASC
    """, params)

    rows = cursor.fetchall()

    data_responden = []

    for row in rows:
        try:
            tanggal = row['tanggal']
            if isinstance(tanggal, str):
                tanggal = datetime.strptime(tanggal, "%Y-%m-%d")

            tanggal_str = tanggal.strftime("%Y-%m-%d")
        except:
            tanggal_str = ""

        data_responden.append({
            "kode": row['kode_responden'],
            "tanggal": tanggal_str,  # 🔥 FIX UTAMA
            "sentimen": row['sentimen'],
            "skor": round(float(row['skor']),2) if row['skor'] else 0,
            "solusi": row['solusi']
        })

    return render_template(
        "dashboard.html",
        total=total,
        harian=harian_dict,
        insight=insight,
        total_refleksi=total_refleksi,
        data_responden=data_responden,
        list_kode=list_kode,
        selected_kode=kode,
        selected_minggu=minggu,
        range_hari=range_hari
    )

# =========================
# RUN
# =========================
if __name__ == '__main__':
    app.run(debug=True)