from flask import Flask, render_template, request, session, redirect
import mysql.connector
import random
import re
from transformers import pipeline
from datetime import datetime

app = Flask(__name__)

app.secret_key = "skripsi2026"

USERNAME = "admin"
PASSWORD = "skripsi123"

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
    database="db_analisis_sentimen_mahasiswa",
    autocommit=True,
    connection_timeout=600
)

cursor = db.cursor(dictionary=True)

# =========================
# SLANG
# =========================
slang_dict = {

    # NEGASI
    "gk": "tidak",
    "ga": "tidak",
    "gak": "tidak",
    "nggak": "tidak",
    "ngga": "tidak",
    "tak": "tidak",
    "tdk": "tidak",

    # PRONOUN
    "gw": "saya",
    "gue": "saya",
    "gua": "saya",
    "akuu": "aku",
    "sy": "saya",
    "aq": "aku",

    "lu": "kamu",
    "lo": "kamu",
    "loe": "kamu",
    "km": "kamu",
    "kmu": "kamu",

    # KATA HUBUNG
    "yg": "yang",
    "dgn": "dengan",
    "dg": "dengan",
    "krn": "karena",
    "krna": "karena",
    "dr": "dari",
    "trs": "terus",
    "trus": "terus",
    "pdhl": "padahal",
    "tp": "tapi",
    "tpi": "tapi",
    "jd": "jadi",
    "jdn": "jadinya",
    "sm": "sama",
    "ama": "sama",

    # INTENSIFIER
    "bgt": "banget",
    "bgtt": "banget",
    "bngt": "banget",
    "parahh": "parah",
    "paraaaah": "parah",

    # EMOSI / KONDISI
    "cape": "capek",
    "capek": "capek",
    "capeek": "capek",
    "capekk": "capek",
    "capee": "capek",

    "bt": "bosan",
    "bete": "kesal",
    "kesel": "kesal",
    "kesell": "kesal",

    "mager": "malas gerak",
    "gabut": "bosan",
    "burn out": "burnout",

    "ovt": "overthinking",
    "overthink": "overthinking",

    "nangis": "menangis",
    "nanges": "menangis",

    "cemes": "cemas",
    "kwatir": "khawatir",

    # AKADEMIK
    "tgs": "tugas",
    "uts": "ujian tengah semester",
    "uas": "ujian akhir semester",
    "matkul": "mata kuliah",
    "dospem": "dosen pembimbing",
    "dospemku": "dosen pembimbing",

    # WAKTU / KONDISI
    "udh": "sudah",
    "udah": "sudah",
    "sdh": "sudah",

    "blm": "belum",
    "belom": "belum",

    "bs": "bisa",
    "gbs": "tidak bisa",
    "gabisa": "tidak bisa",
    "ga bisa": "tidak bisa",
    "nggak bisa": "tidak bisa",

    "hrs": "harus",
    "hrus": "harus",

    "bsk": "besok",
    "kmrn": "kemarin",
    "skrg": "sekarang",

    # AKTIVITAS
    "ngerjain": "mengerjakan",
    "ngerasa": "merasa",
    "ngerasain": "merasakan",
    "ngikut": "mengikuti",
    "ngulang": "mengulang",
    "ngeluh": "mengeluh",
    "ngantuk": "mengantuk",
    "ngumpul": "berkumpul",

    # INTERNET / CASUAL
    "gpp": "tidak apa apa",
    "gapapa": "tidak apa apa",
    "gakpapa": "tidak apa apa",

    "wkwk": "",
    "wkwwk": "",
    "hehe": "",
    "huhu": "",

    "pls": "tolong",
    "plis": "tolong",

    "thx": "terima kasih",
    "makasih": "terima kasih",
    "makasi": "terima kasih",

    # UMUM
    "org": "orang",
    "ortu": "orang tua",
    "tmn": "teman",
    "temen": "teman",
    "tmn2": "teman teman",

    "dll": "dan lain lain"
}

# =========================
# PREPROCESS
# =========================
def preprocessing_lengkap(teks):

    # lowercase
    teks = teks.lower()

    # hapus link
    teks = re.sub(
        r'http\S+|www\S+',
        '',
        teks
    )

    # hapus karakter aneh
    teks = re.sub(
        r'[^a-zA-Z0-9\s]',
        ' ',
        teks
    )

    # hapus spasi berlebih
    teks = re.sub(
        r'\s+',
        ' ',
        teks
    ).strip()

    # slang normalization
    kata = teks.split()

    teks = " ".join([
        slang_dict.get(k, k)
        for k in kata
    ])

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

# =============================
# SUBMIT
# =============================
@app.route('/submit', methods=['POST'])
def submit():

    kode = request.form['kode']
    tanggal = request.form['tanggal']
    isi = request.form['isi']

    # ================= VALIDASI
    if not kode:

        return render_template(
            'index.html',
            error='Anda belum mengisi kode responden.',
            kode=kode,
            tanggal=tanggal,
            isi=isi
        )

    if not tanggal:

        return render_template(
            'index.html',
            error='Anda belum mengisi tanggal.',
            kode=kode,
            tanggal=tanggal,
            isi=isi
        )

    if not isi.strip():

        return render_template(
            'index.html',
            error='Anda belum mengisi refleksi harian.',
            kode=kode,
            tanggal=tanggal,
            isi=isi
        )

    # ================= CEK DUPLIKAT TANGGAL
    cursor.execute("""
    SELECT COUNT(*) AS total
    FROM refleksi_mahasiswa
    WHERE kode_responden=%s
    AND DATE(tanggal)=%s
    """, (kode, tanggal))

    cek = cursor.fetchone()

    if cek["total"] > 0:
        return render_template(
            'index.html',
            error='Anda sudah mengisi refleksi pada tanggal tersebut. Silakan pilih tanggal lain.',
            kode=kode,
            tanggal=tanggal,
            isi=isi
        )

    # ================= PREPROCESS
    isi_bersih = preprocessing_lengkap(isi)

    print(isi_bersih)

    hasil = classifier(isi_bersih)[0]

    # Koreksi beberapa kalimat netral
    teks = isi_bersih.lower()

    if (
        "seperti biasa" in teks or
        "berjalan seperti biasa" in teks or
        "biasa saja" in teks or
        "tidak ada yang istimewa" in teks
    ):
        hasil["label"] = "neutral" 

    sentimen = {
        "positive": "Positif",
        "negative": "Negatif"
    }.get(hasil['label'], "Netral")

    solusi = get_solusi(sentimen)

    # ================= SIMPAN DATABASE
    cursor.execute("""
        INSERT INTO refleksi_mahasiswa
        (
            kode_responden,
            tanggal,
            isi_refleksi,
            hasil_preprocessing,
            sentimen,
            skor,
            solusi
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, (
        kode,
        tanggal,
        isi,
        isi_bersih,
        sentimen,
        float(hasil['score']),
        solusi
    ))

    print("AKAN DISIMPAN =", isi_bersih)

    db.commit()

    session['kode_responden'] = kode

    return render_template('success.html')

# =========================
# PERBAIKI DATA LAMA
# =========================
@app.route('/perbaiki-data')
def perbaiki_data():

    cursor.execute("""
        SELECT id, isi_refleksi
        FROM refleksi_mahasiswa
        WHERE id IN (218, 219, 224, 231, 233, 265, 274, 278, 279, 280)
    """)

    data = cursor.fetchall()

    print("JUMLAH DATA =", len(data))

    total = 0

    for row in data:

        isi = row['isi_refleksi']

        # preprocessing
        isi_bersih = preprocessing_lengkap(isi)

        # analisis IndoBERT
        hasil = classifier(isi_bersih)[0]

        sentimen = {
            "positive": "Positif",
            "negative": "Negatif"
        }.get(hasil['label'], "Netral")

        skor = float(hasil['score'])

        solusi = get_solusi(sentimen)

        print("====================")
        print("ID =", row['id'])
        print("SKOR =", skor)

        # update database
        cursor.execute("""
            UPDATE refleksi_mahasiswa
            SET
                hasil_preprocessing = %s,
                sentimen = %s,
                skor = %s,
                solusi = %s
            WHERE id = %s
        """, (
            isi_bersih,
            sentimen,
            skor,
            solusi,
            row['id']
        ))

        total += 1

    db.commit()

    return f"{total} data berhasil diperbaiki"

# =========================
# LOGIN
# =========================
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        if username == USERNAME and password == PASSWORD:

            session['login'] = True
            session['responden'] = False

            return redirect('/dashboard')

        return render_template(
            'login.html',
            error='Username atau Password salah'
        )

    return render_template('login.html')

# =========================
# DASHBOARD RESPONDEN
# =========================
@app.route('/dashboard-saya')
def dashboard_saya():

    session["responden"] = True

    kode = session.get("kode_responden")

    return redirect(f"/dashboard?kode={kode}&minggu=9")


# =========================
# DASHBOARD
# =========================
@app.route('/dashboard')
def dashboard():

    if not session.get("login"):
        return redirect("/login")

    responden = session.get("responden", False)
    print("RESPONDEN =", responden)

    kode = request.args.get('kode')
    minggu = request.args.get('minggu')

    # ================= LIST MAHASISWA
    cursor.execute("""
        SELECT DISTINCT kode_responden
        FROM refleksi_mahasiswa
        ORDER BY kode_responden ASC
    """)

    list_kode = [
        row['kode_responden']
        for row in cursor.fetchall()
    ]

    # ================= JIKA BELUM PILIH FILTER
    if not kode or not minggu:

        return render_template(

            "dashboard.html",

            total={
                "Positif": 0,
                "Negatif": 0,
                "Netral": 0
            },

            harian={},

            insight="",

            total_refleksi=0,

            data_responden=[],

            list_kode=list_kode,

            selected_kode="",

            selected_minggu="",

            range_hari=[]

        )

    # ================= FILTER QUERY
    filter_query = "WHERE MONTH(tanggal)=3"

    params = []

    # ================= FILTER MAHASISWA
    if kode != "semua":

        filter_query += " AND kode_responden = %s"

        params.append(kode)

    # ================= FILTER MINGGU
    minggu_map = {
        "9": (1,7),
        "10": (8,14),
        "11": (15,21),
        "12": (22,31)
    }

    if minggu in minggu_map:

        start, end = minggu_map[minggu]

        filter_query += " AND DAY(tanggal) BETWEEN %s AND %s"

        params.extend([start, end])

    # ================= RANGE HARI
    range_hari = list(range(1, 32))

    if kode and kode != "semua" and minggu in minggu_map:

        start, end = minggu_map[minggu]
        range_hari = list(range(start, end + 1))

    # ================= TOTAL
    cursor.execute(f"""
        SELECT COUNT(*) as total
        FROM refleksi_mahasiswa
        {filter_query}
    """, params)

    total_refleksi = int(cursor.fetchone()['total'])

    minimal_data = total_refleksi >=7

    # ================= DISTRIBUSI
    cursor.execute(f"""
        SELECT sentimen, COUNT(*) as jumlah
        FROM refleksi_mahasiswa
        {filter_query}
        GROUP BY sentimen
    """, params)

    total = {
        "Positif": 0,
        "Negatif": 0,
        "Netral": 0
    }

    for row in cursor.fetchall():
        total[row['sentimen']] = int(row['jumlah'])

    # ================= HARIAN
    cursor.execute(f"""
        SELECT tanggal, sentimen
        FROM refleksi_mahasiswa
        {filter_query}
    """, params)

    data = cursor.fetchall()

    harian_dict = {
        str(i): []
        for i in range(1, 32)
    }

    skor_list = []

    for row in data:

        try:
            tanggal = row['tanggal']

            if isinstance(tanggal, str):
                tanggal = datetime.strptime(
                    tanggal,
                    "%Y-%m-%d"
                )

            hari = str(tanggal.day)

            skor = sentimen_ke_skor(
                row['sentimen']
            )

            harian_dict[hari].append(skor)

            skor_list.append(skor)

        except:
            continue


# ================= INSIGHT
    insight = ""

    penjelasan_komposisi = ""
    penjelasan_tren = ""

    avg_skor = 0

    if skor_list:

        avg_skor = sum(skor_list) / len(skor_list)

        total_data = len(skor_list)

        positif = total["Positif"]
        negatif = total["Negatif"]
        netral = total["Netral"]

        dominan = max(total, key=total.get)

        # ================= NAMA PERIODE
        if minggu == "9":
            periode = "Minggu 1"

        elif minggu == "10":
            periode = "Minggu 2"

        elif minggu == "11":
            periode = "Minggu 3"

        elif minggu == "12":
            periode = "Minggu 4"

        else:
            periode = "Bulan Maret"

        # ================= AMBIL REFLEKSI
        cursor.execute(f"""
            SELECT isi_refleksi
            FROM refleksi_mahasiswa
            {filter_query}
        """, params)

        refleksi_data = cursor.fetchall()

        semua_teks = " ".join([
            str(row["isi_refleksi"]).lower()
            for row in refleksi_data
            if row["isi_refleksi"]
        ])

       # ================= KATA KUNCI EMOSIONAL

        kata_tekanan = [

            "capek", "lelah", "kelelahan",
            "stres", "stress", "bingung",
            "cemas", "takut", "sedih",
            "tertekan", "burnout",
            "malas", "khawatir",
            "terbebani", "beban",
            "kesulitan", "frustrasi",
            "frustasi", "gagal",
            "insecure", "down",
            "overthinking", "panik",
            "gelisah", "bosan",
            "marah", "kecewa",
            "sulit", "kewalahan",
            "melelahkan", "pressure",
            "tidak semangat",
            "nggak semangat", "berat" 
        ]

        kata_positif = [

            "senang", "semangat",
            "bahagia", "baik",
            "bersyukur", "produktif",
            "tenang", "lancar",
            "optimis", "lega",
            "nyaman", "terbantu",
            "membaik", "berhasil",
            "termotivasi",
            "percaya diri",
            "fokus", "kuat",
            "pulih", "aman",
            "lebih baik",
            "lebih tenang",
            "lebih nyaman",
            "lebih fokus"
        ]

        kata_netral = [

            "cukup", "masih",
            "lumayan", "biasa",
            "normal", "oke",
            "stabil",
            "seperti biasa",
            "jalan saja",
            "baik-baik saja"
        ]

        ada_tekanan = any(
            kata in semua_teks
            for kata in kata_tekanan
        )

        ada_positif = any(
            kata in semua_teks
            for kata in kata_positif
        )

        ada_netral = any(
            kata in semua_teks
            for kata in kata_netral
        )

        # ================= INSIGHT SEMUA MAHASISWA
        if kode == "semua":

            if dominan == "Negatif":

                insight = (
                    f"Berdasarkan hasil analisis refleksi mahasiswa "
                    f"pada {periode}, kondisi emosional mahasiswa "
                    f"lebih banyak menunjukkan tekanan selama proses "
                    f"penyusunan skripsi. "
                )

                if ada_tekanan:
                    insight += (
                        "Hal tersebut terlihat dari beberapa refleksi "
                        "yang menggambarkan kelelahan, kesulitan "
                        "mengatur waktu, serta berbagai tantangan "
                        "yang dihadapi selama penyusunan skripsi. "
                    )

                if minggu != "bulan":

                    insight += (
                        "Hasil pada minggu ini menjadi bagian dari "
                        "pemantauan perkembangan kondisi emosional "
                        "mahasiswa. Kondisi ini perlu mendapat "
                        "perhatian agar tetap terjaga pada minggu "
                        "berikutnya."
                    )

                else:

                    insight += (
                        "Selama satu bulan pengamatan, pola tersebut "
                        "muncul lebih sering dibandingkan kondisi "
                        "emosional lainnya. Temuan ini menjadi dasar "
                        "dalam proses deteksi dini risiko kesehatan "
                        "mental mahasiswa."
                    )

            elif dominan == "Positif":

                insight = (
                    f"Berdasarkan hasil analisis refleksi mahasiswa "
                    f"pada {periode}, kondisi emosional mahasiswa "
                    f"menunjukkan perkembangan yang baik selama proses "
                    f"penyusunan skripsi. "
                )

                if ada_positif:
                    insight += (
                        "Hal tersebut terlihat dari beberapa refleksi "
                        "yang menggambarkan kemampuan mahasiswa dalam "
                        "beradaptasi serta tetap memiliki motivasi "
                        "meskipun menghadapi berbagai tantangan. "
                    )

                if minggu != "bulan":

                    insight += (
                        "Hasil pada minggu ini menjadi bagian dari "
                        "pemantauan perkembangan kondisi emosional "
                        "mahasiswa. Kondisi positif ini diharapkan "
                        "dapat dipertahankan pada minggu berikutnya."
                    )

                else:

                    insight += (
                        "Selama satu bulan pengamatan, kondisi positif "
                        "lebih sering muncul dibandingkan kondisi "
                        "emosional lainnya. Hal ini menunjukkan bahwa "
                        "sebagian besar mahasiswa mampu menjaga "
                        "keseimbangan emosional selama proses "
                        "penyusunan skripsi."
                    )

            else:

                insight = (
                    f"Berdasarkan hasil analisis refleksi mahasiswa "
                    f"pada {periode}, kondisi emosional mahasiswa "
                    f"menunjukkan variasi yang relatif seimbang. "
                )

                insight += (
                    "Refleksi yang dituliskan menunjukkan bahwa "
                    "pengalaman emosional mahasiswa masih beragam "
                    "sehingga belum terlihat pola yang lebih dominan. "
                )

                if minggu != "bulan":

                    insight += (
                        "Hasil pada minggu ini menjadi bagian dari "
                        "pemantauan perkembangan kondisi emosional "
                        "mahasiswa. Perkembangan kondisi ini tetap "
                        "perlu dipantau pada minggu berikutnya."
                    )

                else:

                    insight += (
                        "Selama satu bulan pengamatan belum terlihat "
                        "kondisi emosional yang mendominasi secara "
                        "konsisten. Hal ini menunjukkan bahwa "
                        "pengalaman emosional mahasiswa masih berubah "
                        "mengikuti dinamika selama proses penyusunan "
                        "skripsi."
                    )

        # ================= INSIGHT MAHASISWA TERTENTU
        else:

            if dominan == "Negatif":

                insight = (
                    f"Berdasarkan hasil analisis refleksi {kode} "
                    f"pada {periode}, mayoritas refleksi menunjukkan "
                    f"sentimen negatif. "
                )

                if ada_tekanan:
                    insight += (
                        "Hal tersebut tercermin dari isi refleksi yang "
                        "lebih banyak menggambarkan tekanan selama proses "
                        "penyusunan skripsi, rasa lelah, maupun kesulitan "
                        "dalam mengelola aktivitas sehari-hari. "
                    )

                if minggu != "bulan":

                    insight += (
                        "Hasil pada minggu ini menjadi bagian dari "
                        "pemantauan perkembangan kondisi emosional "
                        "mahasiswa selama periode pengamatan. "
                        "Mahasiswa diharapkan mulai lebih "
                        "memperhatikan keseimbangan antara proses "
                        "penyusunan skripsi dan waktu istirahat pada "
                        "minggu berikutnya."
                    )

                else:

                    insight += (
                        "Secara keseluruhan, hasil pengamatan selama satu "
                        "bulan menunjukkan bahwa sentimen negatif lebih "
                        "mendominasi dibandingkan sentimen lainnya. "
                        "Temuan ini menjadi dasar dalam proses deteksi "
                        "dini risiko kesehatan mental mahasiswa."
                    )

            elif dominan == "Positif":

                insight = (
                    f"Berdasarkan hasil analisis refleksi {kode} "
                    f"pada {periode}, mayoritas refleksi menunjukkan "
                    f"sentimen positif. "
                )

                if ada_positif:
                    insight += (
                        "Hal tersebut terlihat dari isi refleksi yang "
                        "lebih banyak menggambarkan kemampuan mahasiswa "
                        "dalam beradaptasi dengan proses penyusunan "
                        "skripsi meskipun masih menghadapi beberapa "
                        "tantangan selama pengerjaan. "
                    )

                if minggu != "bulan":

                    insight += (
                        "Hasil pada minggu ini menjadi bagian dari "
                        "pemantauan perkembangan kondisi emosional "
                        "mahasiswa selama periode pengamatan. "
                        "Kondisi positif ini diharapkan dapat "
                        "dipertahankan pada minggu berikutnya."
                    )

                else:

                    insight += (
                        "Secara keseluruhan, hasil pengamatan selama satu "
                        "bulan menunjukkan bahwa sentimen positif lebih "
                        "mendominasi dibandingkan sentimen lainnya. "
                        "Hal ini menunjukkan bahwa mahasiswa mampu "
                        "menjaga kondisi emosional selama proses "
                        "penyusunan skripsi."
                    )

            else:

                insight = (
                    f"Berdasarkan hasil analisis refleksi {kode} "
                    f"pada {periode}, distribusi sentimen menunjukkan "
                    f"kondisi yang relatif seimbang antara sentimen "
                    f"positif, negatif, dan netral. "
                )

                insight += (
                    "Hal ini menunjukkan bahwa pengalaman emosional "
                    "mahasiswa pada periode tersebut masih bervariasi "
                    "sehingga belum terlihat pola emosi yang dominan. "
                )

                if minggu != "bulan":

                    insight += (
                        "Hasil pada minggu ini menjadi bagian dari "
                        "pemantauan perkembangan kondisi emosional "
                        "mahasiswa selama periode pengamatan. "
                        "Kondisi ini diharapkan tetap terjaga sambil "
                        "terus memantau perkembangannya pada minggu "
                        "berikutnya."
                    )

                else:

                    insight += (
                        "Secara keseluruhan, hasil pengamatan selama satu "
                        "bulan menunjukkan bahwa tidak terdapat satu "
                        "sentimen yang mendominasi secara konsisten. "
                        "Kondisi ini menggambarkan bahwa pengalaman "
                        "emosional mahasiswa selama proses penyusunan "
                        "skripsi masih bersifat dinamis."
                    )

    # ================= PENJELASAN KOMPOSISI
    total_semua = (
        total["Positif"] +
        total["Negatif"] +
        total["Netral"]
    )

    if total_semua > 0:

        persen_positif = round(
            (total["Positif"] / total_semua) * 100, 1
        )

        persen_negatif = round(
            (total["Negatif"] / total_semua) * 100, 1
        )

        persen_netral = round(
            (total["Netral"] / total_semua) * 100, 1
        )

        dominan_sentimen = max(
            total,
            key=total.get
        )

        penjelasan_komposisi = (
            f"Dari total {total_semua} refleksi, "
            f"sentimen {dominan_sentimen.lower()} "
            f"mendominasi. Sentimen positif "
            f"({persen_positif}%), negatif "
            f"({persen_negatif}%), dan netral "
            f"({persen_netral}%)."
        )

    # ================= PENJELASAN TREN
    if avg_skor > 0:

        penjelasan_tren = (
            f"Tren sentimen pada {periode} "
            f"cenderung positif dan menunjukkan "
            f"kondisi emosional yang relatif baik."
        )

    elif avg_skor < 0:

        penjelasan_tren = (
            f"Tren sentimen pada {periode} "
            f"cenderung negatif dan menunjukkan "
            f"adanya tekanan emosional."
        )

    else:

        penjelasan_tren = (
            f"Tren sentimen pada {periode} "
            f"menunjukkan kondisi emosional "
            f"yang relatif stabil."
        )

    # ================= LIST MAHASISWA
    cursor.execute("""
        SELECT DISTINCT kode_responden
        FROM refleksi_mahasiswa
        ORDER BY kode_responden ASC
    """)

    list_kode = [
        row['kode_responden']
        for row in cursor.fetchall()
    ]

   # ================= DETAIL DATA
    cursor.execute(f"""
        SELECT
            kode_responden,
            tanggal,
            isi_refleksi,
            hasil_preprocessing,
            sentimen,
            skor,
            solusi
        FROM refleksi_mahasiswa
        {filter_query}
        ORDER BY 
            CAST(SUBSTRING(kode_responden, 4) AS UNSIGNED),
            tanggal ASC
    """, params)

    rows = cursor.fetchall()

    data_responden = []

    for row in rows:

        try:

            tanggal = row['tanggal']

            if isinstance(tanggal, str):

                tanggal = datetime.strptime(
                    tanggal,
                    "%d-%m-%Y"
                )

            tanggal_str = tanggal.strftime(
                "%d-%m-%Y"
            )

        except:

            tanggal_str = ""

        data_responden.append({

            "kode": row['kode_responden'],

            "tanggal": tanggal_str,

            "refleksi": row['isi_refleksi'],

            "hasil_preprocessing":
            row['hasil_preprocessing'],

            "sentimen": row['sentimen'],

            "skor": round(
                float(row['skor']),
                2
            ) if row['skor'] else 0,

            "solusi": row['solusi']

        })

   # ================= KATA EMOSIONAL TERDETEKSI
    kata_positif = [
        "tenang", "lega", "senang",
        "bahagia", "semangat",
        "bersyukur", "baik",
        "membantu", "ringan",
        "berhasil", "nyaman"
    ]

    kata_negatif = [
        "capek", "lelah", "stres",
        "cemas", "takut",
        "sedih", "tertekan",
        "khawatir", "beban",
        "kesulitan", "bingung", "berat"
    ]

    kata_netral = [
        "biasa", "cukup",
        "lumayan", "menjalani",
        "masih", "oke"
    ]

    kata_terdeteksi = {
        "positif": {},
        "negatif": {},
        "netral": {}
    }

    for item in data_responden:

        teks = item["refleksi"].lower()

        # ================= POSITIF
        for kata in kata_positif:

            jumlah = teks.count(kata)

            if jumlah > 0:

                if kata in kata_terdeteksi["positif"]:

                    kata_terdeteksi[
                        "positif"
                    ][kata] += jumlah

                else:

                    kata_terdeteksi[
                        "positif"
                    ][kata] = jumlah

        # ================= NEGATIF
        for kata in kata_negatif:

            jumlah = teks.count(kata)

            if jumlah > 0:

                if kata in kata_terdeteksi["negatif"]:

                    kata_terdeteksi[
                        "negatif"
                    ][kata] += jumlah

                else:

                    kata_terdeteksi[
                        "negatif"
                    ][kata] = jumlah

        # ================= NETRAL
        for kata in kata_netral:

            jumlah = teks.count(kata)

            if jumlah > 0:

                if kata in kata_terdeteksi["netral"]:

                    kata_terdeteksi[
                        "netral"
                    ][kata] += jumlah

                else:

                    kata_terdeteksi[
                        "netral"
                    ][kata] = jumlah

    # ================= URUTKAN BERDASARKAN FREKUENSI
    kata_terdeteksi["positif"] = dict(
        sorted(
            kata_terdeteksi[
                "positif"
            ].items(),
            key=lambda x: x[1],
            reverse=True
        )
    )

    kata_terdeteksi["negatif"] = dict(
        sorted(
            kata_terdeteksi[
                "negatif"
            ].items(),
            key=lambda x: x[1],
            reverse=True
        )
    )

    kata_terdeteksi["netral"] = dict(
        sorted(
            kata_terdeteksi[
                "netral"
            ].items(),
            key=lambda x: x[1],
            reverse=True
        )
    )

    # ================= RISIKO DINI
    indikasi_risiko = "Belum dianalisis"
    warna_risiko = "secondary"
    penjelasan_risiko = ""

    positif = total["Positif"]
    negatif = total["Negatif"]
    netral = total["Netral"]

    # ================= RISIKO RENDAH
    if positif > negatif:

        indikasi_risiko = "Rendah"

        warna_risiko = "success"

        penjelasan_risiko = (
            "Sentimen positif lebih dominan "
            "dibandingkan sentimen negatif "
            "selama periode pengamatan. "
            "Hal ini menunjukkan kecenderungan "
            "hasil refleksi yang relatif positif "
            "berdasarkan analisis sentimen."
        )

    # ================= RISIKO SEDANG
    elif negatif > positif and negatif < (positif + netral):

        indikasi_risiko = "Sedang"

        warna_risiko = "warning"

        penjelasan_risiko = (
            "Sentimen negatif merupakan "
            "kategori yang paling dominan, "
            "namun belum mendominasi "
            "keseluruhan hasil analisis. "
            "Kondisi ini menunjukkan adanya "
            "indikasi awal yang perlu "
            "dipantau pada periode berikutnya."
        )

    # ================= PERLU PEMANTAUAN
    else:

        indikasi_risiko = "Perlu Pemantauan"

        warna_risiko = "danger"

        penjelasan_risiko = (
            "Sentimen negatif mendominasi "
            "hasil analisis selama periode "
            "pengamatan. Kondisi ini "
            "menunjukkan adanya indikasi "
            "awal risiko kesehatan mental "
            "yang memerlukan pemantauan "
            "lebih lanjut. Hasil ini bukan "
            "merupakan diagnosis klinis."
        )

# ================= REKOMENDASI
    rekomendasi = ""

    if indikasi_risiko == "Rendah":

        rekomendasi = (
            "Mahasiswa disarankan untuk "
            "mempertahankan pola aktivitas "
            "yang mendukung kestabilan "
            "emosional, seperti menjaga "
            "keseimbangan antara aktivitas "
            "akademik, waktu istirahat, dan "
            "interaksi sosial yang positif. "
            "Kebiasaan yang telah berjalan "
            "dengan baik dapat terus "
            "dipertahankan untuk mendukung "
            "kesejahteraan emosional selama "
            "proses perkuliahan."
        )

    elif indikasi_risiko == "Sedang":

        rekomendasi = (
            "Mahasiswa disarankan untuk "
            "melakukan evaluasi terhadap "
            "faktor-faktor yang dapat "
            "memengaruhi kondisi emosional, "
            "seperti beban tugas, manajemen "
            "waktu, maupun aktivitas "
            "perkuliahan. Selain itu, menjaga "
            "pola istirahat yang cukup dan "
            "berbagi pengalaman dengan orang "
            "yang dipercaya dapat membantu "
            "mengurangi tekanan emosional yang "
            "mungkin dirasakan."
        )

    else:

        rekomendasi = (
            "Mahasiswa disarankan untuk "
            "lebih memperhatikan faktor-faktor "
            "yang berpotensi menimbulkan "
            "tekanan emosional selama periode "
            "pengamatan. Apabila mengalami "
            "kesulitan dalam menghadapi "
            "tekanan akademik maupun aktivitas "
            "sehari-hari, mahasiswa dapat "
            "mencoba berbagi cerita dengan "
            "orang yang dipercaya, seperti "
            "teman, keluarga, atau dosen "
            "pembimbing. Selain itu, menjaga "
            "pola istirahat, manajemen waktu, "
            "dan dukungan sosial yang positif "
            "dapat membantu menjaga kondisi "
            "emosional secara lebih baik."
        )

    return render_template(

        "dashboard.html",

        total=total,

        harian=harian_dict,

        insight=insight,

        penjelasan_komposisi=penjelasan_komposisi,

        penjelasan_tren=penjelasan_tren,

        total_refleksi=total_refleksi,

        data_responden=data_responden,

        list_kode=list_kode,

        selected_kode=kode,

        selected_minggu=minggu,

        range_hari=range_hari,

        kata_terdeteksi=kata_terdeteksi,

        indikasi_risiko=indikasi_risiko,

        warna_risiko=warna_risiko,

        penjelasan_risiko=penjelasan_risiko,

        rekomendasi=rekomendasi,

        minimal_data=minimal_data,

        responden=responden
    )

# =========================
# RUN
# =========================
if __name__ == '__main__':

    app.run(debug=True)