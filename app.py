import os
import shutil
import sqlite3
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SEED_DB_PATH = os.path.join(BASE_DIR, "klinik.db")
if os.environ.get("VERCEL"):
    DB_PATH = "/tmp/klinik.db"
else:
    DB_PATH = SEED_DB_PATH
SQL_PATH = os.path.join(BASE_DIR, "database.sql")

app = Flask(__name__)
app.secret_key = "klinikcare-tubes-basis-data-secret"


def ensure_db():
    if os.environ.get("VERCEL") and not os.path.exists(DB_PATH):
        if os.path.exists(SEED_DB_PATH):
            shutil.copyfile(SEED_DB_PATH, DB_PATH)
        else:
            init_db()
    elif not os.path.exists(DB_PATH):
        init_db()


def get_db():
    ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    with open(SQL_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def recalculate_visit_total(conn, id_kunjungan):
    row = conn.execute(
        "SELECT biaya_konsultasi FROM kunjungan WHERE id_kunjungan = ?",
        (id_kunjungan,),
    ).fetchone()
    if not row:
        return
    obat_total = conn.execute(
        "SELECT COALESCE(SUM(subtotal), 0) AS total FROM detail_resep WHERE id_kunjungan = ?",
        (id_kunjungan,),
    ).fetchone()["total"]
    total_biaya = row["biaya_konsultasi"] + obat_total
    conn.execute(
        "UPDATE kunjungan SET total_biaya = ? WHERE id_kunjungan = ?",
        (total_biaya, id_kunjungan),
    )


@app.template_filter("rupiah")
def format_rupiah(value):
    try:
        return f"Rp {int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "Rp 0"


# ============================================================================
# DASHBOARD
# ============================================================================
@app.route("/")
def index():
    conn = get_db()
    stats = {
        "total_pasien": conn.execute("SELECT COUNT(*) FROM pasien").fetchone()[0],
        "total_dokter": conn.execute("SELECT COUNT(*) FROM dokter").fetchone()[0],
        "total_kunjungan": conn.execute("SELECT COUNT(*) FROM kunjungan").fetchone()[0],
        "antrean_aktif": conn.execute(
            "SELECT COUNT(*) FROM kunjungan WHERE status != 'Selesai'"
        ).fetchone()[0],
        "pendapatan": conn.execute(
            "SELECT COALESCE(SUM(total_biaya), 0) FROM kunjungan WHERE status = 'Selesai'"
        ).fetchone()[0],
    }

    recent_visits = conn.execute(
        """
        SELECT k.*, p.no_rm, p.nama_pasien, d.nama_dokter, po.nama_poli
        FROM kunjungan k
        JOIN pasien p ON k.id_pasien = p.id_pasien
        JOIN dokter d ON k.id_dokter = d.id_dokter
        JOIN poli po ON d.id_poli = po.id_poli
        ORDER BY k.id_kunjungan DESC
        LIMIT 8
        """
    ).fetchall()

    low_stock = conn.execute(
        "SELECT * FROM obat WHERE stok <= 30 ORDER BY stok ASC"
    ).fetchall()

    poli_summary = conn.execute(
        """
        SELECT po.nama_poli,
               COUNT(k.id_kunjungan) AS jumlah_kunjungan,
               COALESCE(SUM(k.total_biaya), 0) AS total_pendapatan
        FROM poli po
        LEFT JOIN dokter d ON po.id_poli = d.id_poli
        LEFT JOIN kunjungan k ON d.id_dokter = k.id_dokter
        GROUP BY po.id_poli, po.nama_poli
        ORDER BY jumlah_kunjungan DESC
        """
    ).fetchall()

    conn.close()
    return render_template(
        "index.html",
        stats=stats,
        recent_visits=recent_visits,
        low_stock=low_stock,
        poli_summary=poli_summary,
    )


# ============================================================================
# PASIEN (CRUD)
# ============================================================================
@app.route("/pasien")
def pasien_list():
    q = request.args.get("q", "").strip()
    conn = get_db()
    if q:
        like_q = f"%{q}%"
        rows = conn.execute(
            """
            SELECT * FROM pasien
            WHERE nama_pasien LIKE ? OR no_rm LIKE ? OR nik LIKE ?
            ORDER BY id_pasien DESC
            """,
            (like_q, like_q, like_q),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM pasien ORDER BY id_pasien DESC").fetchall()
    conn.close()
    return render_template("pasien.html", pasien_list=rows, q=q)


@app.route("/pasien/tambah", methods=["POST"])
def pasien_add():
    conn = get_db()
    try:
        count = conn.execute("SELECT COUNT(*) FROM pasien").fetchone()[0] + 1
        no_rm = request.form.get("no_rm") or f"RM-2026-{count:03d}"
        conn.execute(
            """
            INSERT INTO pasien (no_rm, nik, nama_pasien, jenis_kelamin, tanggal_lahir, golongan_darah, no_hp, alamat)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                no_rm,
                request.form["nik"].strip(),
                request.form["nama_pasien"].strip(),
                request.form["jenis_kelamin"],
                request.form["tanggal_lahir"],
                request.form.get("golongan_darah", "-"),
                request.form["no_hp"].strip(),
                request.form["alamat"].strip(),
            ),
        )
        conn.commit()
        flash("Data pasien berhasil ditambahkan.", "success")
    except sqlite3.IntegrityError as e:
        flash(f"Gagal menambahkan pasien (NIK/No RM duplikat): {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("pasien_list"))


@app.route("/pasien/edit/<int:id_pasien>", methods=["POST"])
def pasien_edit(id_pasien):
    conn = get_db()
    try:
        conn.execute(
            """
            UPDATE pasien
            SET nik = ?, nama_pasien = ?, jenis_kelamin = ?, tanggal_lahir = ?,
                golongan_darah = ?, no_hp = ?, alamat = ?
            WHERE id_pasien = ?
            """,
            (
                request.form["nik"].strip(),
                request.form["nama_pasien"].strip(),
                request.form["jenis_kelamin"],
                request.form["tanggal_lahir"],
                request.form.get("golongan_darah", "-"),
                request.form["no_hp"].strip(),
                request.form["alamat"].strip(),
                id_pasien,
            ),
        )
        conn.commit()
        flash("Data pasien berhasil diperbarui.", "success")
    except sqlite3.IntegrityError as e:
        flash(f"Gagal memperbarui pasien: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("pasien_list"))


@app.route("/pasien/hapus/<int:id_pasien>", methods=["POST"])
def pasien_delete(id_pasien):
    conn = get_db()
    try:
        conn.execute("DELETE FROM pasien WHERE id_pasien = ?", (id_pasien,))
        conn.commit()
        flash("Data pasien berhasil dihapus.", "success")
    except sqlite3.IntegrityError:
        flash("Pasien tidak dapat dihapus karena memiliki riwayat kunjungan.", "danger")
    finally:
        conn.close()
    return redirect(url_for("pasien_list"))


# ============================================================================
# DOKTER & POLI (CRUD)
# ============================================================================
@app.route("/dokter")
def dokter_list():
    conn = get_db()
    dokter_rows = conn.execute(
        """
        SELECT d.*, p.nama_poli, p.lokasi_ruangan, p.biaya_konsultasi
        FROM dokter d
        JOIN poli p ON d.id_poli = p.id_poli
        ORDER BY d.id_dokter DESC
        """
    ).fetchall()
    poli_rows = conn.execute("SELECT * FROM poli ORDER BY id_poli ASC").fetchall()
    conn.close()
    return render_template("dokter.html", dokter_list=dokter_rows, poli_list=poli_rows)


@app.route("/dokter/tambah", methods=["POST"])
def dokter_add():
    conn = get_db()
    try:
        conn.execute(
            """
            INSERT INTO dokter (nip, nama_dokter, spesialisasi, no_hp, jadwal_praktik, id_poli)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["nip"].strip(),
                request.form["nama_dokter"].strip(),
                request.form["spesialisasi"].strip(),
                request.form["no_hp"].strip(),
                request.form["jadwal_praktik"].strip(),
                int(request.form["id_poli"]),
            ),
        )
        conn.commit()
        flash("Data dokter berhasil ditambahkan.", "success")
    except sqlite3.IntegrityError as e:
        flash(f"Gagal menambahkan dokter: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("dokter_list"))


@app.route("/dokter/hapus/<int:id_dokter>", methods=["POST"])
def dokter_delete(id_dokter):
    conn = get_db()
    try:
        conn.execute("DELETE FROM dokter WHERE id_dokter = ?", (id_dokter,))
        conn.commit()
        flash("Data dokter berhasil dihapus.", "success")
    except sqlite3.IntegrityError:
        flash("Dokter tidak dapat dihapus karena masih terkait dengan data kunjungan.", "danger")
    finally:
        conn.close()
    return redirect(url_for("dokter_list"))


@app.route("/poli/tambah", methods=["POST"])
def poli_add():
    conn = get_db()
    try:
        conn.execute(
            """
            INSERT INTO poli (kode_poli, nama_poli, lokasi_ruangan, biaya_konsultasi)
            VALUES (?, ?, ?, ?)
            """,
            (
                request.form["kode_poli"].strip().upper(),
                request.form["nama_poli"].strip(),
                request.form["lokasi_ruangan"].strip(),
                int(request.form["biaya_konsultasi"]),
            ),
        )
        conn.commit()
        flash("Data poliklinik berhasil ditambahkan.", "success")
    except sqlite3.IntegrityError as e:
        flash(f"Gagal menambahkan poli: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("dokter_list"))


# ============================================================================
# OBAT / FARMASI (CRUD)
# ============================================================================
@app.route("/obat")
def obat_list():
    conn = get_db()
    rows = conn.execute("SELECT * FROM obat ORDER BY id_obat DESC").fetchall()
    conn.close()
    return render_template("obat.html", obat_list=rows)


@app.route("/obat/tambah", methods=["POST"])
def obat_add():
    conn = get_db()
    try:
        conn.execute(
            """
            INSERT INTO obat (kode_obat, nama_obat, kategori, satuan, harga_satuan, stok)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["kode_obat"].strip().upper(),
                request.form["nama_obat"].strip(),
                request.form["kategori"].strip(),
                request.form["satuan"].strip(),
                int(request.form["harga_satuan"]),
                int(request.form["stok"]),
            ),
        )
        conn.commit()
        flash("Data obat berhasil ditambahkan.", "success")
    except sqlite3.IntegrityError as e:
        flash(f"Gagal menambahkan obat: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("obat_list"))


@app.route("/obat/stok/<int:id_obat>", methods=["POST"])
def obat_update_stock(id_obat):
    conn = get_db()
    try:
        stok_baru = int(request.form["stok"])
        harga_baru = int(request.form["harga_satuan"])
        conn.execute(
            "UPDATE obat SET stok = ?, harga_satuan = ? WHERE id_obat = ?",
            (stok_baru, harga_baru, id_obat),
        )
        conn.commit()
        flash("Stok dan harga obat berhasil diperbarui.", "success")
    except Exception as e:
        flash(f"Gagal memperbarui obat: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("obat_list"))


@app.route("/obat/hapus/<int:id_obat>", methods=["POST"])
def obat_delete(id_obat):
    conn = get_db()
    try:
        conn.execute("DELETE FROM obat WHERE id_obat = ?", (id_obat,))
        conn.commit()
        flash("Data obat berhasil dihapus.", "success")
    except sqlite3.IntegrityError:
        flash("Obat tidak dapat dihapus karena sudah digunakan pada resep kunjungan.", "danger")
    finally:
        conn.close()
    return redirect(url_for("obat_list"))


# ============================================================================
# KUNJUNGAN & REKAM MEDIS + RESEP OBAT
# ============================================================================
@app.route("/kunjungan")
def kunjungan_list():
    status_filter = request.args.get("status", "").strip()
    conn = get_db()
    base_query = """
        SELECT k.*, p.no_rm, p.nama_pasien, d.nama_dokter, po.nama_poli
        FROM kunjungan k
        JOIN pasien p ON k.id_pasien = p.id_pasien
        JOIN dokter d ON k.id_dokter = d.id_dokter
        JOIN poli po ON d.id_poli = po.id_poli
    """
    if status_filter:
        visits = conn.execute(
            base_query + " WHERE k.status = ? ORDER BY k.id_kunjungan DESC",
            (status_filter,),
        ).fetchall()
    else:
        visits = conn.execute(base_query + " ORDER BY k.id_kunjungan DESC").fetchall()

    pasien_rows = conn.execute("SELECT id_pasien, no_rm, nama_pasien FROM pasien ORDER BY nama_pasien").fetchall()
    dokter_rows = conn.execute(
        """
        SELECT d.id_dokter, d.nama_dokter, po.nama_poli, po.biaya_konsultasi
        FROM dokter d JOIN poli po ON d.id_poli = po.id_poli
        ORDER BY po.nama_poli
        """
    ).fetchall()
    conn.close()
    return render_template(
        "kunjungan.html",
        visits=visits,
        pasien_list=pasien_rows,
        dokter_list=dokter_rows,
        status_filter=status_filter,
        today=date.today().isoformat(),
    )


@app.route("/kunjungan/tambah", methods=["POST"])
def kunjungan_add():
    conn = get_db()
    try:
        id_pasien = int(request.form["id_pasien"])
        id_dokter = int(request.form["id_dokter"])
        tgl = request.form["tanggal_kunjungan"]
        keluhan = request.form["keluhan"].strip()

        poli_row = conn.execute(
            """
            SELECT po.biaya_konsultasi
            FROM dokter d JOIN poli po ON d.id_poli = po.id_poli
            WHERE d.id_dokter = ?
            """,
            (id_dokter,),
        ).fetchone()
        biaya_konsul = poli_row["biaya_konsultasi"] if poli_row else 50000

        count_today = conn.execute(
            "SELECT COUNT(*) FROM kunjungan WHERE tanggal_kunjungan = ?", (tgl,)
        ).fetchone()[0] + 1
        no_antrean = f"ANT-{tgl.replace('-', '')}-{count_today:03d}"

        conn.execute(
            """
            INSERT INTO kunjungan (no_antrean, id_pasien, id_dokter, tanggal_kunjungan, keluhan, status, biaya_konsultasi, total_biaya)
            VALUES (?, ?, ?, ?, ?, 'Menunggu', ?, ?)
            """,
            (no_antrean, id_pasien, id_dokter, tgl, keluhan, biaya_konsul, biaya_konsul),
        )
        conn.commit()
        flash(f"Kunjungan terdaftar dengan nomor antrean {no_antrean}.", "success")
    except Exception as e:
        flash(f"Gagal mendaftarkan kunjungan: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("kunjungan_list"))


@app.route("/kunjungan/<int:id_kunjungan>")
def kunjungan_detail(id_kunjungan):
    conn = get_db()
    visit = conn.execute(
        """
        SELECT k.*, p.no_rm, p.nik, p.nama_pasien, p.jenis_kelamin, p.tanggal_lahir,
               p.golongan_darah, p.no_hp, p.alamat,
               d.nama_dokter, d.spesialisasi, po.nama_poli, po.lokasi_ruangan
        FROM kunjungan k
        JOIN pasien p ON k.id_pasien = p.id_pasien
        JOIN dokter d ON k.id_dokter = d.id_dokter
        JOIN poli po ON d.id_poli = po.id_poli
        WHERE k.id_kunjungan = ?
        """,
        (id_kunjungan,),
    ).fetchone()
    if not visit:
        conn.close()
        flash("Data kunjungan tidak ditemukan.", "danger")
        return redirect(url_for("kunjungan_list"))

    resep_list = conn.execute(
        """
        SELECT dr.*, o.kode_obat, o.nama_obat, o.satuan, o.harga_satuan
        FROM detail_resep dr
        JOIN obat o ON dr.id_obat = o.id_obat
        WHERE dr.id_kunjungan = ?
        ORDER BY dr.id_detail ASC
        """,
        (id_kunjungan,),
    ).fetchall()

    obat_tersedia = conn.execute(
        "SELECT * FROM obat WHERE stok > 0 ORDER BY nama_obat ASC"
    ).fetchall()
    conn.close()
    return render_template(
        "kunjungan_detail.html",
        visit=visit,
        resep_list=resep_list,
        obat_tersedia=obat_tersedia,
    )


@app.route("/kunjungan/<int:id_kunjungan>/update", methods=["POST"])
def kunjungan_update(id_kunjungan):
    conn = get_db()
    try:
        conn.execute(
            """
            UPDATE kunjungan
            SET diagnosa = ?, tindakan = ?, status = ?
            WHERE id_kunjungan = ?
            """,
            (
                request.form["diagnosa"].strip(),
                request.form["tindakan"].strip(),
                request.form["status"],
                id_kunjungan,
            ),
        )
        conn.commit()
        flash("Rekam medis kunjungan berhasil diperbarui.", "success")
    except Exception as e:
        flash(f"Gagal memperbarui rekam medis: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("kunjungan_detail", id_kunjungan=id_kunjungan))


@app.route("/kunjungan/<int:id_kunjungan>/resep/tambah", methods=["POST"])
def resep_add(id_kunjungan):
    conn = get_db()
    try:
        id_obat = int(request.form["id_obat"])
        jumlah = int(request.form["jumlah"])
        aturan_pakai = request.form["aturan_pakai"].strip()

        obat = conn.execute(
            "SELECT * FROM obat WHERE id_obat = ?", (id_obat,)
        ).fetchone()
        if not obat:
            flash("Obat tidak ditemukan.", "danger")
            return redirect(url_for("kunjungan_detail", id_kunjungan=id_kunjungan))

        if obat["stok"] < jumlah:
            flash(f"Stok {obat['nama_obat']} tidak mencukupi (tersisa {obat['stok']}).", "danger")
            return redirect(url_for("kunjungan_detail", id_kunjungan=id_kunjungan))

        subtotal = obat["harga_satuan"] * jumlah
        conn.execute(
            """
            INSERT INTO detail_resep (id_kunjungan, id_obat, jumlah, aturan_pakai, subtotal)
            VALUES (?, ?, ?, ?, ?)
            """,
            (id_kunjungan, id_obat, jumlah, aturan_pakai, subtotal),
        )
        conn.execute(
            "UPDATE obat SET stok = stok - ? WHERE id_obat = ?",
            (jumlah, id_obat),
        )
        recalculate_visit_total(conn, id_kunjungan)
        conn.commit()
        flash(f"Obat {obat['nama_obat']} ditambahkan ke resep.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Gagal menambahkan resep: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("kunjungan_detail", id_kunjungan=id_kunjungan))


@app.route("/kunjungan/<int:id_kunjungan>/resep/hapus/<int:id_detail>", methods=["POST"])
def resep_delete(id_kunjungan, id_detail):
    conn = get_db()
    try:
        detail = conn.execute(
            "SELECT * FROM detail_resep WHERE id_detail = ? AND id_kunjungan = ?",
            (id_detail, id_kunjungan),
        ).fetchone()
        if detail:
            conn.execute(
                "UPDATE obat SET stok = stok + ? WHERE id_obat = ?",
                (detail["jumlah"], detail["id_obat"]),
            )
            conn.execute("DELETE FROM detail_resep WHERE id_detail = ?", (id_detail,))
            recalculate_visit_total(conn, id_kunjungan)
            conn.commit()
            flash("Item resep dihapus dan stok obat dikembalikan.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Gagal menghapus resep: {e}", "danger")
    finally:
        conn.close()
    return redirect(url_for("kunjungan_detail", id_kunjungan=id_kunjungan))


# ============================================================================
# LAPORAN ANALITIK SQL
# ============================================================================
@app.route("/laporan")
def laporan():
    conn = get_db()
    pendapatan_poli = conn.execute(
        """
        SELECT po.kode_poli, po.nama_poli,
               COUNT(k.id_kunjungan) AS total_kunjungan,
               SUM(CASE WHEN k.status = 'Selesai' THEN 1 ELSE 0 END) AS kunjungan_selesai,
               COALESCE(SUM(k.total_biaya), 0) AS total_pendapatan
        FROM poli po
        LEFT JOIN dokter d ON po.id_poli = d.id_poli
        LEFT JOIN kunjungan k ON d.id_dokter = k.id_dokter
        GROUP BY po.id_poli, po.kode_poli, po.nama_poli
        ORDER BY total_pendapatan DESC
        """
    ).fetchall()

    obat_terlaris = conn.execute(
        """
        SELECT o.kode_obat, o.nama_obat, o.kategori, o.stok,
               COALESCE(SUM(dr.jumlah), 0) AS total_diresepkan,
               COALESCE(SUM(dr.subtotal), 0) AS total_penjualan
        FROM obat o
        LEFT JOIN detail_resep dr ON o.id_obat = dr.id_obat
        GROUP BY o.id_obat, o.kode_obat, o.nama_obat, o.kategori, o.stok
        ORDER BY total_diresepkan DESC, o.nama_obat ASC
        """
    ).fetchall()

    top_pasien = conn.execute(
        """
        SELECT p.no_rm, p.nama_pasien, p.jenis_kelamin,
               COUNT(k.id_kunjungan) AS jumlah_berobat,
               COALESCE(SUM(k.total_biaya), 0) AS total_transaksi
        FROM pasien p
        LEFT JOIN kunjungan k ON p.id_pasien = k.id_pasien
        GROUP BY p.id_pasien, p.no_rm, p.nama_pasien, p.jenis_kelamin
        ORDER BY jumlah_berobat DESC, total_transaksi DESC
        """
    ).fetchall()

    conn.close()
    return render_template(
        "laporan.html",
        pendapatan_poli=pendapatan_poli,
        obat_terlaris=obat_terlaris,
        top_pasien=top_pasien,
    )


@app.route("/api/health")
def api_health():
    conn = get_db()
    tables = [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    ]
    conn.close()
    return jsonify({"status": "ok", "tables": tables})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
