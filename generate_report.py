import os
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ERD_PATH = os.path.join(BASE_DIR, "erd_klinikcare.png")
DOCX_PATH = os.path.join(BASE_DIR, "Laporan_TUBES_Basis_Data_KlinikCare.docx")

BLACK = RGBColor(0, 0, 0)


def generate_erd_image(output_path):
    """Membuat diagram ERD/Skema Relasional bersih menggunakan Pillow."""
    W, H = 1400, 920
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("timesbd.ttf", 22)
        font_hdr = ImageFont.truetype("timesbd.ttf", 17)
        font_body = ImageFont.truetype("times.ttf", 15)
        font_rel = ImageFont.truetype("timesbd.ttf", 14)
    except OSError:
        font_title = ImageFont.load_default()
        font_hdr = font_title
        font_body = font_title
        font_rel = font_title

    draw.text(
        (W // 2, 28),
        "ENTITY RELATIONSHIP DIAGRAM (SKEMA RELASIONAL) - KLINIKCARE",
        fill="black",
        font=font_title,
        anchor="mm",
    )

    def draw_table(x, y, w, title, cols):
        row_h = 24
        hdr_h = 34
        total_h = hdr_h + len(cols) * row_h + 10
        draw.rectangle([x, y, x + w, y + total_h], outline="black", width=2, fill="#ffffff")
        draw.rectangle([x, y, x + w, y + hdr_h], outline="black", width=2, fill="#e2e8f0")
        draw.text((x + w // 2, y + hdr_h // 2), title, fill="black", font=font_hdr, anchor="mm")
        cy = y + hdr_h + 6
        for col in cols:
            draw.text((x + 12, cy), col, fill="black", font=font_body)
            cy += row_h
        return (x, y, x + w, y + total_h)

    t_poli = draw_table(60, 90, 320, "poli", [
        "PK  id_poli (INT)",
        "UQ  kode_poli (VARCHAR)",
        "    nama_poli (VARCHAR)",
        "    lokasi_ruangan (VARCHAR)",
        "    biaya_konsultasi (INT)",
    ])

    t_dokter = draw_table(520, 80, 340, "dokter", [
        "PK  id_dokter (INT)",
        "UQ  nip (VARCHAR)",
        "    nama_dokter (VARCHAR)",
        "    spesialisasi (VARCHAR)",
        "    no_hp (VARCHAR)",
        "    jadwal_praktik (VARCHAR)",
        "FK  id_poli (INT) -> poli",
    ])

    t_pasien = draw_table(60, 420, 330, "pasien", [
        "PK  id_pasien (INT)",
        "UQ  no_rm (VARCHAR)",
        "UQ  nik (VARCHAR)",
        "    nama_pasien (VARCHAR)",
        "    jenis_kelamin (CHAR)",
        "    tanggal_lahir (DATE)",
        "    golongan_darah (VARCHAR)",
        "    no_hp (VARCHAR)",
        "    alamat (TEXT)",
        "    tanggal_daftar (TIMESTAMP)",
    ])

    t_kunjungan = draw_table(520, 410, 350, "kunjungan", [
        "PK  id_kunjungan (INT)",
        "UQ  no_antrean (VARCHAR)",
        "FK  id_pasien (INT) -> pasien",
        "FK  id_dokter (INT) -> dokter",
        "    tanggal_kunjungan (DATE)",
        "    keluhan (TEXT)",
        "    diagnosa (TEXT)",
        "    tindakan (TEXT)",
        "    status (VARCHAR)",
        "    biaya_konsultasi (INT)",
        "    total_biaya (INT)",
    ])

    t_detail = draw_table(1000, 430, 340, "detail_resep", [
        "PK  id_detail (INT)",
        "FK  id_kunjungan (INT) -> kunjungan",
        "FK  id_obat (INT) -> obat",
        "    jumlah (INT)",
        "    aturan_pakai (VARCHAR)",
        "    subtotal (INT)",
    ])

    t_obat = draw_table(1000, 90, 340, "obat", [
        "PK  id_obat (INT)",
        "UQ  kode_obat (VARCHAR)",
        "    nama_obat (VARCHAR)",
        "    kategori (VARCHAR)",
        "    satuan (VARCHAR)",
        "    harga_satuan (INT)",
        "    stok (INT)",
    ])

    # Garis relasi
    # poli (1) -> dokter (N)
    draw.line([(t_poli[2], 170), (t_dokter[0], 170)], fill="black", width=2)
    draw.text((445, 152), "1 : N", fill="black", font=font_rel, anchor="mm")

    # dokter (1) -> kunjungan (N)
    draw.line([(690, t_dokter[3]), (690, t_kunjungan[1])], fill="black", width=2)
    draw.text((718, (t_dokter[3] + t_kunjungan[1]) // 2), "1 : N", fill="black", font=font_rel)

    # pasien (1) -> kunjungan (N)
    draw.line([(t_pasien[2], 540), (t_kunjungan[0], 540)], fill="black", width=2)
    draw.text((455, 522), "1 : N", fill="black", font=font_rel, anchor="mm")

    # kunjungan (1) -> detail_resep (N)
    draw.line([(t_kunjungan[2], 540), (t_detail[0], 540)], fill="black", width=2)
    draw.text((935, 522), "1 : N", fill="black", font=font_rel, anchor="mm")

    # obat (1) -> detail_resep (N)
    draw.line([(1170, t_obat[3]), (1170, t_detail[1])], fill="black", width=2)
    draw.text((1198, (t_obat[3] + t_detail[1]) // 2), "1 : N", fill="black", font=font_rel)

    draw.text(
        (W // 2, H - 30),
        "Keterangan: PK = Primary Key, FK = Foreign Key, UQ = Unique Key | Relasi N:M Kunjungan-Obat dimediasi oleh detail_resep",
        fill="black",
        font=font_body,
        anchor="mm",
    )
    img.save(output_path)


def set_run_tnr(run, bold=False, italic=False, size=12):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.color.rgb = BLACK
    run.bold = bold
    run.italic = italic
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), "Times New Roman")


def add_p(doc, text="", bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6, line_spacing=1.5):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        set_run_tnr(r, bold=bold, italic=italic, size=12)
    return p


def add_heading_tnr(doc, text, center=False):
    align = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    set_run_tnr(r, bold=True, size=12)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    set_run_tnr(r, size=12)
    return p


def add_code_block(doc, code_text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F3F4F6"/>')
    p._p.get_or_add_pPr().append(shd)
    r = p.add_run(code_text.strip())
    set_run_tnr(r, size=12)
    return p


def add_table_tnr(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for idx, h in enumerate(headers):
        cell = table.rows[0].cells[idx]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h)
        set_run_tnr(r, bold=True, size=12)
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="E5E7EB"/>')
        cell._tc.get_or_add_tcPr().append(shd)

    for r_idx, row_data in enumerate(rows, start=1):
        for c_idx, val in enumerate(row_data):
            cell = table.rows[r_idx].cells[c_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(val))
            set_run_tnr(r, size=12)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def build_report():
    generate_erd_image(ERD_PATH)

    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(3)
        section.bottom_margin = Cm(3)
        section.left_margin = Cm(4)
        section.right_margin = Cm(3)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = BLACK

    # =========================================================================
    # COVER PAGE
    # =========================================================================
    add_p(doc, "LAPORAN TUGAS BESAR BASIS DATA", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    add_p(
        doc,
        "PERANCANGAN DAN IMPLEMENTASI SISTEM INFORMASI MANAJEMEN KLINIK KESEHATAN DAN REKAM MEDIS (KLINIKCARE)",
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=36,
    )
    add_p(doc, "Disusun Untuk Memenuhi Tugas Besar Mata Kuliah Basis Data", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=48)

    add_p(doc, "Disusun Oleh:", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    add_p(doc, "Nama : [Isi Nama Lengkap]", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "NIM : [Isi NIM]", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "Kelas : [Isi Kelas / Kelompok]", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=72)

    add_p(doc, "PROGRAM STUDI TEKNIK INFORMATIKA", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "FAKULTAS TEKNIK", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "UNIVERSITAS TADULAKO", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    add_p(doc, "2026", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)

    doc.add_page_break()

    # =========================================================================
    # KATA PENGANTAR
    # =========================================================================
    add_heading_tnr(doc, "KATA PENGANTAR", center=True)
    add_p(
        doc,
        "Puji syukur ke hadirat Tuhan Yang Maha Esa atas segala rahmat dan karunia-Nya sehingga penulis dapat menyelesaikan Laporan Tugas Besar Mata Kuliah Basis Data dengan judul \"Perancangan dan Implementasi Sistem Informasi Manajemen Klinik Kesehatan dan Rekam Medis (KlinikCare)\" tepat pada waktunya.",
    )
    add_p(
        doc,
        "Laporan ini disusun untuk mendokumentasikan proses perancangan basis data relasional mulai dari identifikasi entitas, pembuatan Entity Relationship Diagram (ERD), normalisasi hingga bentuk normal ketiga (3NF), penyusunan kamus data, hingga implementasi aplikasi berbasis web menggunakan Python Flask dan SQLite3.",
    )
    add_p(
        doc,
        "Penulis menyadari bahwa laporan ini masih memiliki kekurangan. Oleh karena itu, kritik dan saran yang membangun sangat diharapkan demi penyempurnaan karya ilmiah maupun sistem yang telah dibangun. Semoga laporan ini dapat memberikan manfaat bagi pembaca dan mahasiswa yang mempelajari perancangan basis data.",
    )
    add_p(doc, "Palu, Desember 2026", align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=24)
    add_p(doc, "Penulis", align=WD_ALIGN_PARAGRAPH.RIGHT)

    doc.add_page_break()

    # =========================================================================
    # DAFTAR ISI
    # =========================================================================
    add_heading_tnr(doc, "DAFTAR ISI", center=True)
    toc_items = [
        "KATA PENGANTAR",
        "DAFTAR ISI",
        "BAB I PENDAHULUAN",
        "    1.1 Latar Belakang",
        "    1.2 Rumusan Masalah",
        "    1.3 Tujuan Pembuatan Sistem",
        "    1.4 Manfaat",
        "BAB II PERANCANGAN BASIS DATA",
        "    2.1 Identifikasi Entitas dan Atribut",
        "    2.2 Entity Relationship Diagram (ERD)",
        "    2.3 Skema Relasional dan Kardinalitas",
        "    2.4 Normalisasi Basis Data (1NF, 2NF, 3NF)",
        "    2.5 Kamus Data (Data Dictionary)",
        "BAB III IMPLEMENTASI BASIS DATA DAN APLIKASI",
        "    3.1 Lingkungan Pengembangan",
        "    3.2 Implementasi DDL (Data Definition Language)",
        "    3.3 Implementasi DML dan Query Analitik",
        "    3.4 Fitur-Fitur Aplikasi Web KlinikCare",
        "BAB IV PENGUJIAN SISTEM",
        "    4.1 Skenario dan Hasil Pengujian",
        "BAB V PENUTUP",
        "    5.1 Kesimpulan",
        "    5.2 Saran",
        "DAFTAR PUSTAKA",
    ]
    for item in toc_items:
        add_p(doc, item, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3)

    doc.add_page_break()

    # =========================================================================
    # BAB I PENDAHULUAN
    # =========================================================================
    add_heading_tnr(doc, "BAB I\nPENDAHULUAN", center=True)

    add_heading_tnr(doc, "1.1 Latar Belakang")
    add_p(
        doc,
        "Pengelolaan data pelayanan kesehatan pada klinik pratama maupun poliklinik masih sering menghadapi kendala apabila dilakukan secara manual atau menggunakan pencatatan berbasis kertas. Kendala tersebut meliputi kesulitan pencarian riwayat rekam medis pasien, ketidaksesuaian stok obat di bagian farmasi akibat tidak tercatat secara real-time, serta lambatnya proses rekapitulasi pendapatan harian per poliklinik.",
    )
    add_p(
        doc,
        "Untuk mengatasi permasalahan tersebut, diperlukan sebuah sistem basis data relasional yang terstruktur dengan baik serta terintegrasi dengan antarmuka aplikasi web. Aplikasi KlinikCare dirancang menggunakan enam tabel utama yang saling berelasi, sehingga data pasien, dokter, poliklinik, kunjungan medis, stok obat, dan detail resep dapat dikelola secara konsisten, akurat, dan bebas dari redundansi data.",
    )

    add_heading_tnr(doc, "1.2 Rumusan Masalah")
    add_bullet(doc, "Bagaimana merancang skema basis data relasional yang ternormalisasi hingga Bentuk Normal Ketiga (3NF) untuk mengelola operasional klinik kesehatan?")
    add_bullet(doc, "Bagaimana menerapkan integritas referensial (Foreign Key) serta mekanisme pengurangan stok obat otomatis saat resep ditambahkan?")
    add_bullet(doc, "Bagaimana membangun antarmuka aplikasi web yang memudahkan petugas klinik dalam melakukan operasi CRUD (Create, Read, Update, Delete) dan melihat laporan analitik?")

    add_heading_tnr(doc, "1.3 Tujuan Pembuatan Sistem")
    add_bullet(doc, "Merancang dan mengimplementasikan basis data relasional manajemen klinik kesehatan yang terdiri dari tabel poli, dokter, pasien, obat, kunjungan, dan detail_resep.")
    add_bullet(doc, "Membangun aplikasi web KlinikCare berbasis Python Flask dan SQLite3 yang mendukung pengelolaan antrean kunjungan, rekam medis, farmasi, dan laporan analitik SQL.")

    add_heading_tnr(doc, "1.4 Manfaat")
    add_bullet(doc, "Mempercepat proses pendaftaran pasien, pencatatan diagnosa dokter, dan perhitungan total tagihan konsultasi beserta obat.")
    add_bullet(doc, "Menjaga konsistensi stok obat melalui pembaruan stok otomatis setiap kali transaksi resep dilakukan atau dibatalkan.")

    doc.add_page_break()

    # =========================================================================
    # BAB II PERANCANGAN BASIS DATA
    # =========================================================================
    add_heading_tnr(doc, "BAB II\nPERANCANGAN BASIS DATA", center=True)

    add_heading_tnr(doc, "2.1 Identifikasi Entitas dan Atribut")
    add_p(
        doc,
        "Berdasarkan kebutuhan operasional klinik kesehatan, sistem KlinikCare memodelkan enam entitas utama sebagai berikut:",
    )
    add_bullet(doc, "Poli (poli): menyimpan data master poliklinik, lokasi ruangan, dan tarif konsultasi dasar.")
    add_bullet(doc, "Dokter (dokter): menyimpan data tenaga medis beserta jadwal praktik dan keterkaitannya dengan poliklinik tertentu.")
    add_bullet(doc, "Pasien (pasien): menyimpan data identitas pasien meliputi Nomor Rekam Medis (No. RM), NIK, jenis kelamin, tanggal lahir, golongan darah, nomor HP, dan alamat.")
    add_bullet(doc, "Obat (obat): menyimpan inventaris obat farmasi meliputi kode obat, nama, kategori, satuan, harga satuan, dan jumlah stok.")
    add_bullet(doc, "Kunjungan (kunjungan): mencatat transaksi pendaftaran, nomor antrean, keluhan, diagnosa, tindakan medis, status pemeriksaan, serta total biaya.")
    add_bullet(doc, "Detail Resep (detail_resep): entitas asosiatif yang menjembatani relasi banyak-ke-banyak (N:M) antara Kunjungan dan Obat.")

    add_heading_tnr(doc, "2.2 Entity Relationship Diagram (ERD)")
    add_p(
        doc,
        "Gambar di bawah ini menunjukkan rancangan skema relasional beserta kunci utama (Primary Key) dan kunci tamu (Foreign Key) antar tabel pada sistem KlinikCare:",
    )
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(ERD_PATH, width=Inches(5.6))
    add_p(doc, "Gambar 2.1 Skema Relasional Basis Data KlinikCare", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

    add_heading_tnr(doc, "2.3 Skema Relasional dan Kardinalitas")
    add_bullet(doc, "poli (1) -> dokter (N): Satu poliklinik dapat memiliki banyak dokter, sedangkan satu dokter bertugas pada satu poliklinik.")
    add_bullet(doc, "pasien (1) -> kunjungan (N): Satu pasien dapat melakukan banyak kunjungan pemeriksaan, sedangkan satu kunjungan dimiliki oleh tepat satu pasien.")
    add_bullet(doc, "dokter (1) -> kunjungan (N): Satu dokter dapat menangani banyak kunjungan pasien.")
    add_bullet(doc, "kunjungan (N) <-> obat (M) melalui detail_resep: Satu kunjungan dapat memiliki banyak item obat dalam resep, dan satu jenis obat dapat diresepkan pada banyak kunjungan.")

    add_heading_tnr(doc, "2.4 Normalisasi Basis Data (1NF, 2NF, 3NF)")
    add_p(
        doc,
        "Untuk menjamin bebas dari anomali penyisipan (insert), pembaruan (update), dan penghapusan (delete), skema basis data telah melalui tahapan normalisasi:",
    )
    add_bullet(doc, "First Normal Form (1NF): Seluruh atribut pada setiap tabel bersifat atomik (tidak ada nilai ganda dalam satu sel) dan setiap tabel memiliki Primary Key yang unik.")
    add_bullet(doc, "Second Normal Form (2NF): Semua atribut non-kunci bergantung penuh secara fungsional pada Primary Key. Pada relasi banyak-ke-banyak antara kunjungan dan obat, atribut jumlah, aturan_pakai, dan subtotal dipisahkan ke tabel detail_resep.")
    add_bullet(doc, "Third Normal Form (3NF): Tidak terdapat ketergantungan transitif antar atribut non-kunci. Sebagai contoh, atribut nama_poli, lokasi_ruangan, dan biaya_konsultasi tidak disimpan di tabel dokter maupun kunjungan melainkan dipisahkan ke tabel poli.")

    add_heading_tnr(doc, "2.5 Kamus Data (Data Dictionary)")
    add_p(doc, "Berikut adalah spesifikasi kamus data untuk tabel-tabel utama pada basis data KlinikCare:")

    add_table_tnr(
        doc,
        ["Tabel", "Nama Kolom", "Tipe Data", "Keterangan / Constraint"],
        [
            ["poli", "id_poli", "INTEGER", "PRIMARY KEY, AUTOINCREMENT"],
            ["poli", "kode_poli", "VARCHAR(10)", "UNIQUE, NOT NULL"],
            ["poli", "nama_poli", "VARCHAR(100)", "NOT NULL"],
            ["poli", "biaya_konsultasi", "INTEGER", "NOT NULL, DEFAULT 50000"],
            ["dokter", "id_dokter", "INTEGER", "PRIMARY KEY, AUTOINCREMENT"],
            ["dokter", "nip", "VARCHAR(20)", "UNIQUE, NOT NULL"],
            ["dokter", "id_poli", "INTEGER", "FOREIGN KEY -> poli(id_poli)"],
            ["pasien", "id_pasien", "INTEGER", "PRIMARY KEY, AUTOINCREMENT"],
            ["pasien", "no_rm", "VARCHAR(20)", "UNIQUE, NOT NULL"],
            ["pasien", "nik", "VARCHAR(16)", "UNIQUE, NOT NULL"],
            ["obat", "id_obat", "INTEGER", "PRIMARY KEY, AUTOINCREMENT"],
            ["obat", "stok", "INTEGER", "CHECK (stok >= 0)"],
            ["kunjungan", "id_kunjungan", "INTEGER", "PRIMARY KEY, AUTOINCREMENT"],
            ["kunjungan", "id_pasien", "INTEGER", "FOREIGN KEY -> pasien(id_pasien)"],
            ["kunjungan", "id_dokter", "INTEGER", "FOREIGN KEY -> dokter(id_dokter)"],
            ["detail_resep", "id_detail", "INTEGER", "PRIMARY KEY, AUTOINCREMENT"],
            ["detail_resep", "id_kunjungan", "INTEGER", "FOREIGN KEY -> kunjungan(id_kunjungan)"],
            ["detail_resep", "id_obat", "INTEGER", "FOREIGN KEY -> obat(id_obat)"],
        ],
    )

    doc.add_page_break()

    # =========================================================================
    # BAB III IMPLEMENTASI BASIS DATA DAN APLIKASI
    # =========================================================================
    add_heading_tnr(doc, "BAB III\nIMPLEMENTASI BASIS DATA DAN APLIKASI", center=True)

    add_heading_tnr(doc, "3.1 Lingkungan Pengembangan")
    add_bullet(doc, "Sistem Operasi: Windows")
    add_bullet(doc, "Bahasa Pemrograman & Framework Web: Python 3.12 dengan Flask")
    add_bullet(doc, "Sistem Manajemen Basis Data (DBMS): SQLite3 (skrip SQL kompatibel standar DDL/DML)")
    add_bullet(doc, "Antarmuka Pengguna: HTML5, CSS3, dan Jinja2 Template Engine")

    add_heading_tnr(doc, "3.2 Implementasi DDL (Data Definition Language)")
    add_p(
        doc,
        "Berikut adalah cuplikan perintah SQL DDL untuk membentuk tabel kunjungan dan detail_resep beserta batasan Foreign Key dan CHECK constraint:",
    )
    add_code_block(
        doc,
        """CREATE TABLE IF NOT EXISTS kunjungan (
    id_kunjungan INTEGER PRIMARY KEY AUTOINCREMENT,
    no_antrean VARCHAR(20) NOT NULL UNIQUE,
    id_pasien INTEGER NOT NULL,
    id_dokter INTEGER NOT NULL,
    tanggal_kunjungan DATE NOT NULL,
    keluhan TEXT NOT NULL,
    diagnosa TEXT DEFAULT '-',
    tindakan TEXT DEFAULT '-',
    status VARCHAR(20) NOT NULL DEFAULT 'Menunggu',
    biaya_konsultasi INTEGER NOT NULL DEFAULT 0,
    total_biaya INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (id_pasien) REFERENCES pasien(id_pasien),
    FOREIGN KEY (id_dokter) REFERENCES dokter(id_dokter)
);""",
    )

    add_heading_tnr(doc, "3.3 Implementasi DML dan Query Analitik")
    add_p(
        doc,
        "Aplikasi memanfaatkan query JOIN multi-tabel dan fungsi agregasi (COUNT, SUM, COALESCE) untuk menghasilkan laporan rekapitulasi pendapatan per poliklinik:",
    )
    add_code_block(
        doc,
        """SELECT po.kode_poli, po.nama_poli,
       COUNT(k.id_kunjungan) AS total_kunjungan,
       COALESCE(SUM(k.total_biaya), 0) AS total_pendapatan
FROM poli po
LEFT JOIN dokter d ON po.id_poli = d.id_poli
LEFT JOIN kunjungan k ON d.id_dokter = k.id_dokter
GROUP BY po.id_poli, po.kode_poli, po.nama_poli
ORDER BY total_pendapatan DESC;""",
    )

    add_heading_tnr(doc, "3.4 Fitur-Fitur Aplikasi Web KlinikCare")
    add_bullet(doc, "Dashboard Ringkasan: menampilkan jumlah pasien terdaftar, dokter aktif, antrean berjalan, pendapatan selesai, serta peringatan stok obat menipis.")
    add_bullet(doc, "Manajemen Data Pasien: tambah, cari (berdasarkan nama, NIK, atau No. RM), dan hapus data pasien.")
    add_bullet(doc, "Manajemen Dokter & Poliklinik: pengelolaan data dokter yang terhubung ke poliklinik beserta penambahan poliklinik baru.")
    add_bullet(doc, "Manajemen Farmasi & Obat: pengelolaan stok dan harga obat dengan validasi stok minimum.")
    add_bullet(doc, "Kunjungan, Rekam Medis & Resep: pendaftaran antrean, pembaruan diagnosa/status, serta penambahan item resep yang otomatis mengurangi stok obat dan menghitung ulang total tagihan.")
    add_bullet(doc, "Laporan Analitik SQL: menampilkan rekap pendapatan per poli, statistik obat terlaris, dan riwayat transaksi pasien.")

    doc.add_page_break()

    # =========================================================================
    # BAB IV PENGUJIAN SISTEM
    # =========================================================================
    add_heading_tnr(doc, "BAB IV\nPENGUJIAN SISTEM", center=True)

    add_heading_tnr(doc, "4.1 Skenario dan Hasil Pengujian")
    add_p(
        doc,
        "Pengujian dilakukan secara fungsional terhadap seluruh rute aplikasi web dan operasi basis data menggunakan test client Flask. Hasil pengujian ditunjukkan pada Tabel 4.1:",
    )
    add_table_tnr(
        doc,
        ["No", "Skenario Pengujian", "Hasil yang Diharapkan", "Status"],
        [
            ["1", "Akses seluruh halaman utama (Dashboard, Pasien, Dokter, Obat, Kunjungan, Laporan)", "Seluruh halaman merespons HTTP 200 OK tanpa galat", "Berhasil"],
            ["2", "Tambah data pasien baru melalui form POST /pasien/tambah", "Data pasien tersimpan di tabel pasien dan tampil di daftar", "Berhasil"],
            ["3", "Pendaftaran kunjungan pasien baru melalui POST /kunjungan/tambah", "Nomor antrean terbentuk otomatis dan biaya konsultasi terisi dari tabel poli", "Berhasil"],
            ["4", "Penambahan item obat pada detail resep kunjungan", "Subtotal dihitung otomatis, stok obat berkurang, dan total_biaya kunjungan diperbarui", "Berhasil"],
            ["5", "Penghapusan data induk yang masih memiliki relasi (Foreign Key)", "Sistem menolak penghapusan dan menampilkan pesan peringatan integritas data", "Berhasil"],
        ],
    )

    # =========================================================================
    # BAB V PENUTUP
    # =========================================================================
    add_heading_tnr(doc, "BAB V\nPENUTUP", center=True)

    add_heading_tnr(doc, "5.1 Kesimpulan")
    add_bullet(doc, "Perancangan basis data KlinikCare berhasil memodelkan proses bisnis klinik kesehatan ke dalam enam tabel relasional yang telah memenuhi bentuk normal ketiga (3NF).")
    add_bullet(doc, "Implementasi menggunakan Python Flask dan SQLite3 mampu menjalankan operasi CRUD, menjaga integritas referensial Foreign Key, serta menyajikan laporan analitik berbasis query JOIN dan agregasi.")

    add_heading_tnr(doc, "5.2 Saran")
    add_bullet(doc, "Pada pengembangan selanjutnya, sistem dapat ditambahkan fitur autentikasi multi-peran (Admin, Dokter, Apoteker) serta ekspor struk pembayaran dan rekam medis ke format PDF.")

    doc.add_page_break()

    # =========================================================================
    # DAFTAR PUSTAKA
    # =========================================================================
    add_heading_tnr(doc, "DAFTAR PUSTAKA", center=True)
    add_p(doc, "Connolly, T., & Begg, C. (2015). Database Systems: A Practical Approach to Design, Implementation, and Management (6th ed.). Pearson Education.", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
    add_p(doc, "Silberschatz, A., Korth, H. F., & Sudarshan, S. (2020). Database System Concepts (7th ed.). McGraw-Hill Education.", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
    add_p(doc, "Dokumentasi Resmi SQLite3. (2026). SQLite Documentation. Diakses dari https://www.sqlite.org/docs.html", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
    add_p(doc, "Dokumentasi Resmi Flask. (2026). Flask Web Development. Diakses dari https://flask.palletsprojects.com/", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)

    doc.save(DOCX_PATH)
    print("Report generated:", DOCX_PATH)


if __name__ == "__main__":
    build_report()
