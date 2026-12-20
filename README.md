# KlinikCare - Sistem Informasi Manajemen Klinik Kesehatan & Rekam Medis

Tugas Besar Mata Kuliah Basis Data.

## Fitur Utama
- **Dashboard**: Ringkasan jumlah pasien, dokter aktif, antrean berjalan, pendapatan, dan peringatan stok obat menipis.
- **Kunjungan & Rekam Medis**: Pendaftaran antrean pasien, pengisian diagnosa & tindakan dokter, serta resep obat (relasi `N:M` melalui tabel `detail_resep`) dengan pengurangan stok & perhitungan total biaya otomatis.
- **Manajemen Master Data**: CRUD data Pasien, Dokter & Poliklinik, serta Obat/Farmasi.
- **Laporan Analitik SQL**: Rekap pendapatan per poliklinik, statistik penggunaan obat, dan riwayat transaksi pasien menggunakan `LEFT JOIN`, `GROUP BY`, `COUNT`, dan `SUM`.

## Struktur Basis Data (3NF)
1. `poli`
2. `dokter`
3. `pasien`
4. `obat`
5. `kunjungan`
6. `detail_resep`

Skrip SQL lengkap tersedia di `database.sql` dan diagram ERD di `erd_klinikcare.png`.

## Cara Menjalankan
```bash
pip install flask
python app.py
```
Buka browser dan akses `http://127.0.0.1:5000`.
