-- ============================================================================
-- TUGAS BESAR BASIS DATA
-- Tema: Sistem Informasi Manajemen Klinik Kesehatan & Rekam Medis (KlinikCare)
-- DBMS: SQLite3 / Kompatibel MySQL (DDL & DML Standar)
-- ============================================================================

-- 1. Tabel Poli (Master Data Poliklinik)
CREATE TABLE IF NOT EXISTS poli (
    id_poli INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_poli VARCHAR(10) NOT NULL UNIQUE,
    nama_poli VARCHAR(100) NOT NULL,
    lokasi_ruangan VARCHAR(50) NOT NULL,
    biaya_konsultasi INTEGER NOT NULL DEFAULT 50000
);

-- 2. Tabel Dokter (Berelasi N:1 dengan Poli)
CREATE TABLE IF NOT EXISTS dokter (
    id_dokter INTEGER PRIMARY KEY AUTOINCREMENT,
    nip VARCHAR(20) NOT NULL UNIQUE,
    nama_dokter VARCHAR(100) NOT NULL,
    spesialisasi VARCHAR(100) NOT NULL,
    no_hp VARCHAR(20) NOT NULL,
    jadwal_praktik VARCHAR(100) NOT NULL,
    id_poli INTEGER NOT NULL,
    FOREIGN KEY (id_poli) REFERENCES poli(id_poli) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- 3. Tabel Pasien (Master Data Pasien)
CREATE TABLE IF NOT EXISTS pasien (
    id_pasien INTEGER PRIMARY KEY AUTOINCREMENT,
    no_rm VARCHAR(20) NOT NULL UNIQUE,
    nik VARCHAR(16) NOT NULL UNIQUE,
    nama_pasien VARCHAR(100) NOT NULL,
    jenis_kelamin CHAR(1) NOT NULL CHECK (jenis_kelamin IN ('L', 'P')),
    tanggal_lahir DATE NOT NULL,
    golongan_darah VARCHAR(3) DEFAULT '-',
    no_hp VARCHAR(20) NOT NULL,
    alamat TEXT NOT NULL,
    tanggal_daftar TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Tabel Obat (Master Data Farmasi / Inventaris Obat)
CREATE TABLE IF NOT EXISTS obat (
    id_obat INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_obat VARCHAR(15) NOT NULL UNIQUE,
    nama_obat VARCHAR(100) NOT NULL,
    kategori VARCHAR(50) NOT NULL,
    satuan VARCHAR(30) NOT NULL,
    harga_satuan INTEGER NOT NULL,
    stok INTEGER NOT NULL DEFAULT 0 CHECK (stok >= 0)
);

-- 5. Tabel Kunjungan (Transaksi Pemeriksaan & Rekam Medis)
CREATE TABLE IF NOT EXISTS kunjungan (
    id_kunjungan INTEGER PRIMARY KEY AUTOINCREMENT,
    no_antrean VARCHAR(20) NOT NULL UNIQUE,
    id_pasien INTEGER NOT NULL,
    id_dokter INTEGER NOT NULL,
    tanggal_kunjungan DATE NOT NULL,
    keluhan TEXT NOT NULL,
    diagnosa TEXT DEFAULT '-',
    tindakan TEXT DEFAULT '-',
    status VARCHAR(20) NOT NULL DEFAULT 'Menunggu' CHECK (status IN ('Menunggu', 'Diperiksa', 'Selesai')),
    biaya_konsultasi INTEGER NOT NULL DEFAULT 0,
    total_biaya INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (id_pasien) REFERENCES pasien(id_pasien) ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (id_dokter) REFERENCES dokter(id_dokter) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- 6. Tabel Detail Resep (Relasi N:M antara Kunjungan dan Obat)
CREATE TABLE IF NOT EXISTS detail_resep (
    id_detail INTEGER PRIMARY KEY AUTOINCREMENT,
    id_kunjungan INTEGER NOT NULL,
    id_obat INTEGER NOT NULL,
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    aturan_pakai VARCHAR(100) NOT NULL,
    subtotal INTEGER NOT NULL,
    FOREIGN KEY (id_kunjungan) REFERENCES kunjungan(id_kunjungan) ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (id_obat) REFERENCES obat(id_obat) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ============================================================================
-- DATA AWAL (SEEDING DML)
-- ============================================================================

INSERT OR IGNORE INTO poli (id_poli, kode_poli, nama_poli, lokasi_ruangan, biaya_konsultasi) VALUES
(1, 'POL-UMM', 'Poli Umum', 'Lantai 1 - R.101', 50000),
(2, 'POL-GIG', 'Poli Gigi & Mulut', 'Lantai 1 - R.102', 85000),
(3, 'POL-ANK', 'Poli Anak', 'Lantai 2 - R.201', 75000),
(4, 'POL-MAT', 'Poli Mata', 'Lantai 2 - R.202', 90000);

INSERT OR IGNORE INTO dokter (id_dokter, nip, nama_dokter, spesialisasi, no_hp, jadwal_praktik, id_poli) VALUES
(1, 'DOK-198801', 'dr. Andi Pratama', 'Dokter Umum', '081234567801', 'Senin - Jumat, 08:00 - 14:00', 1),
(2, 'DOK-199004', 'drg. Sinta Dewi', 'Kedokteran Gigi', '081234567802', 'Senin - Kamis, 09:00 - 15:00', 2),
(3, 'DOK-198511', 'dr. Budi Santoso, Sp.A', 'Spesialis Anak', '081234567803', 'Selasa - Sabtu, 10:00 - 16:00', 3),
(4, 'DOK-199207', 'dr. Citra Lestari, Sp.M', 'Spesialis Mata', '081234567804', 'Senin, Rabu, Jumat, 13:00 - 17:00', 4);

INSERT OR IGNORE INTO pasien (id_pasien, no_rm, nik, nama_pasien, jenis_kelamin, tanggal_lahir, golongan_darah, no_hp, alamat) VALUES
(1, 'RM-2026-001', '7271011505990001', 'Ahmad Fauzan', 'L', '1999-05-15', 'O', '085241001122', 'Jl. Moh. Hatta No. 12, Palu'),
(2, 'RM-2026-002', '7271022008010002', 'Nadia Rahmawati', 'P', '2001-08-20', 'A', '085241003344', 'Jl. Soekarno Hatta No. 45, Palu'),
(3, 'RM-2026-003', '7271031011180003', 'Rizky Ramadhan', 'L', '2018-11-10', 'B', '085241005566', 'Jl. Tadulako No. 8, Palu'),
(4, 'RM-2026-004', '7271040403950004', 'Putri Ayu Wulandari', 'P', '1995-03-04', 'AB', '085241007788', 'Jl. Dewi Sartika No. 21, Palu');

INSERT OR IGNORE INTO obat (id_obat, kode_obat, nama_obat, kategori, satuan, harga_satuan, stok) VALUES
(1, 'OBT-001', 'Paracetamol 500mg', 'Analgesik', 'Strip', 8000, 120),
(2, 'OBT-002', 'Amoxicillin 500mg', 'Antibiotik', 'Strip', 15000, 80),
(3, 'OBT-003', 'Asam Mefenamat 500mg', 'Antiinflamasi', 'Strip', 12000, 65),
(4, 'OBT-004', 'Sirup OBH Anak 100ml', 'Batuk & Flu', 'Botol', 25000, 40),
(5, 'OBT-005', 'Cendo Xitrol Tetes Mata', 'Obat Mata', 'Botol', 38000, 25),
(6, 'OBT-006', 'Vitamin C 500mg', 'Suplemen', 'Strip', 10000, 150);

INSERT OR IGNORE INTO kunjungan (id_kunjungan, no_antrean, id_pasien, id_dokter, tanggal_kunjungan, keluhan, diagnosa, tindakan, status, biaya_konsultasi, total_biaya) VALUES
(1, 'ANT-20261220-001', 1, 1, '2026-12-20', 'Demam dan sakit kepala sejak 2 hari', 'Febris / Demam Akut', 'Pemeriksaan fisik dan pemberian obat', 'Selesai', 50000, 76000),
(2, 'ANT-20261220-002', 2, 2, '2026-12-20', 'Nyeri gigi geraham kanan bawah', 'Pulpitis Reversibel', 'Pembersihan kavitas dan penambalan sementara', 'Selesai', 85000, 112000),
(3, 'ANT-20261221-001', 3, 3, '2026-12-21', 'Batuk berdahak dan pilek', 'ISPA Ringan', 'Pemeriksaan saluran napas', 'Diperiksa', 75000, 100000),
(4, 'ANT-20261221-002', 4, 4, '2026-12-21', 'Mata merah dan terasa perih', '-', '-', 'Menunggu', 90000, 90000);

INSERT OR IGNORE INTO detail_resep (id_detail, id_kunjungan, id_obat, jumlah, aturan_pakai, subtotal) VALUES
(1, 1, 1, 2, '3x1 tablet sesudah makan', 16000),
(2, 1, 6, 1, '1x1 tablet pagi hari', 10000),
(3, 2, 3, 1, '3x1 tablet bila nyeri', 12000),
(4, 2, 2, 1, '3x1 tablet dihabiskan', 15000),
(5, 3, 4, 1, '3x1 sendok takar sesudah makan', 25000);
