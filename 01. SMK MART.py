from datetime import datetime
import os
import getpass
import random

FOLDER_PROGRAM = os.path.dirname(os.path.abspath(__file__))

def lokasi_file(nama_file):
    return os.path.join(FOLDER_PROGRAM, nama_file)

def bersihkan(teks):
    return teks.replace("|", "/").strip()

def rupiah(angka):
    return "Rp" + f"{angka:,}".replace(",", ".")

def konfirmasi(pesan):
    """Satu helper konfirmasi untuk semua aksi. Mengembalikan True jika 'y'."""
    while True:
        jawab = input(f"{pesan} (y/t): ").lower().strip()
        if jawab in ("y", "t"):
            return jawab == "y"
        print("Masukkan y atau t.")

def baca_tanggal(teks):
    """Terima yyyy-MM-dd atau dd/MM/yyyy. Kembalikan string yyyy-MM-dd, atau None."""
    teks = teks.strip()
    for pola in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(teks, pola).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None

def stempel(detik=True):
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S" if detik else "%Y-%m-%d %H:%M")

def tambah_baris(nama_file, baris):
    """Menambah satu baris di akhir file tanpa menulis ulang seluruhnya."""
    path = lokasi_file(nama_file)
    perlu_newline = False
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            perlu_newline = f.read(1) != b"\n"
    with open(path, "a", encoding="utf-8") as f:
        if perlu_newline:
            f.write("\n")
        f.write(baris + "\n")


# ==========================================
# TAMPILAN TABEL
# ==========================================
def cetak_tabel_barang(daftar, tampil_status=False):
    if not daftar:
        return
    kolom = [
        ("No", ">", [str(i) for i in range(1, len(daftar) + 1)]),
        ("Kode", "<", [b["kode"] for b in daftar]),
        ("Nama Barang", "<", [b["nama"] for b in daftar]),
        ("Harga Beli", ">", [rupiah(b["harga_beli"]) for b in daftar]),
        ("Harga Jual", ">", [rupiah(b["harga_jual"]) for b in daftar]),
        ("Stok", ">", [str(b["stok"]) for b in daftar]),
    ]
    if tampil_status:
        kolom.append(("Status", "<", [b.get("status", "aktif") for b in daftar]))

    lebar = [max(len(judul), *(len(v) for v in nilai)) for judul, _, nilai in kolom]
    garis = "+" + "+".join("-" * (w + 2) for w in lebar) + "+"
    header = "|" + "|".join(f" {judul:^{w}} " for (judul, _, _), w in zip(kolom, lebar)) + "|"
    print(garis)
    print(header)
    print(garis)
    for i in range(len(daftar)):
        sel = [f" {nilai[i]:{rata}{w}} " for (_, rata, nilai), w in zip(kolom, lebar)]
        print("|" + "|".join(sel) + "|")
    print(garis)
    print(f"Total: {len(daftar)} barang")


# ==========================================
# FILE: USERS
# ==========================================
def simpan_users():
    with open(lokasi_file("users.txt"), "w", encoding="utf-8") as file:
        for id_user, data in users.items():
            file.write(
                id_user + "|" + data["Nama"] + "|" + data["Password"] + "|" +
                data["Posisi"] + "|" + data.get("Status", "aktif") + "\n"
            )

def muat_users():
    try:
        with open(lokasi_file("users.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                data = baris.strip().split("|")
                if len(data) in (4, 5):
                    users[data[0]] = {
                        "Nama": data[1],
                        "Password": data[2],
                        "Posisi": data[3],
                        "Status": data[4] if len(data) == 5 and data[4] else "aktif"
                    }
    except FileNotFoundError:
        pass


# ==========================================
# FILE: BARANG  (satu baris = satu BATCH)
# kode|nama|harga_beli|harga_jual|stok|status
# Kode yang sama boleh muncul berkali-kali. Urutan baris = urutan FIFO.
# ==========================================
baris_salah_barang = 0
contoh_baris_salah = ""

def muat_barang():
    global baris_salah_barang, contoh_baris_salah
    try:
        with open(lokasi_file("barang.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                teks = baris.strip()
                if teks == "":
                    continue
                data = teks.split("|")
                try:
                    if len(data) == 6 and data[5] in ("aktif", "nonaktif"):
                        data_barang.append({
                            "kode": data[0], "nama": data[1],
                            "harga_beli": int(data[2]), "harga_jual": int(data[3]),
                            "stok": int(data[4]), "status": data[5],
                        })
                        continue
                    if len(data) == 5:  # format lama: satu harga
                        harga = int(data[2])
                        data_barang.append({
                            "kode": data[0], "nama": data[1],
                            "harga_beli": harga, "harga_jual": harga,
                            "stok": int(data[3]), "status": data[4],
                        })
                        continue
                except ValueError:
                    pass
                baris_salah_barang += 1
                if contoh_baris_salah == "":
                    contoh_baris_salah = teks
    except FileNotFoundError:
        pass

def rapikan_batch():
    """Buang batch berstok 0. Jika semua batch kosong, sisakan satu baris."""
    buang = set()
    for kode in daftar_kode():
        milik = batch_dari(kode)
        kosong = [b for b in milik if b["stok"] == 0]
        if not kosong:
            continue
        target = kosong[:-1] if len(kosong) == len(milik) else kosong
        buang.update(id(b) for b in target)
    if buang:
        data_barang[:] = [b for b in data_barang if id(b) not in buang]

def simpan_barang():
    if baris_salah_barang > 0:
        print(f"\nPERINGATAN: barang.txt punya {baris_salah_barang} baris rusak.")
        print(f"Contoh: {contoh_baris_salah}")
        print("Format benar: kode|nama|harga_beli|harga_jual|stok|status")
        print("Penyimpanan DIBATALKAN agar data tidak hilang. Perbaiki file dulu.")
        return False
    rapikan_batch()
    with open(lokasi_file("barang.txt"), "w", encoding="utf-8") as file:
        for b in data_barang:
            file.write(
                b["kode"] + "|" + b["nama"] + "|" + str(b["harga_beli"]) + "|" +
                str(b["harga_jual"]) + "|" + str(b["stok"]) + "|" +
                b.get("status", "aktif") + "\n"
            )
    return True


# ==========================================
# FILE: INFO BARANG (stok minimum & supplier per barang)
# kode|stok_minimum|supplier   (stok_minimum kosong = ikut batas umum)
# ==========================================
def muat_info_barang():
    try:
        with open(lokasi_file("barang_info.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                data = baris.strip().split("|")
                if len(data) == 3 and data[0]:
                    minimum = None
                    if data[1].strip().isdigit():
                        minimum = int(data[1])
                    info_barang[data[0]] = {"stok_minimum": minimum, "supplier": data[2]}
    except FileNotFoundError:
        pass

def simpan_info_barang():
    with open(lokasi_file("barang_info.txt"), "w", encoding="utf-8") as file:
        for kode, info in info_barang.items():
            minimum = "" if info["stok_minimum"] is None else str(info["stok_minimum"])
            file.write(f"{kode}|{minimum}|{info['supplier']}\n")

def batas_minimum(kode):
    info = info_barang.get(kode)
    if info and info["stok_minimum"] is not None:
        return info["stok_minimum"]
    return stok_minimum


# ==========================================
# FILE: TRANSAKSI / LOG (format Python dipertahankan)
# ==========================================
def simpan_transaksi():
    with open(lokasi_file("transaksi.txt"), "w", encoding="utf-8") as file:
        for data in transaksi:
            file.write(
                data["waktu"] + "|" + data["nama"] + "|" + data["kode"] + "|" +
                str(data["jumlah"]) + "|" + str(data["total"]) + "|" +
                str(data["harga_beli"]) + "\n"
            )

def muat_transaksi():
    try:
        with open(lokasi_file("transaksi.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                data = baris.strip().split("|")
                try:
                    if len(data) == 6:
                        transaksi.append({
                            "waktu": data[0], "nama": data[1], "kode": data[2],
                            "jumlah": int(data[3]), "total": int(data[4]),
                            "harga_beli": int(data[5])
                        })
                    elif len(data) == 5:
                        jumlah, total = int(data[3]), int(data[4])
                        transaksi.append({
                            "waktu": data[0], "nama": data[1], "kode": data[2],
                            "jumlah": jumlah, "total": total,
                            "harga_beli": total // jumlah if jumlah > 0 else 0,
                            "modal_estimasi": True
                        })
                except ValueError:
                    pass
    except FileNotFoundError:
        pass

def simpan_barang_masuk():
    with open(lokasi_file("barang_masuk.txt"), "w", encoding="utf-8") as file:
        for data in barang_masuk:
            file.write(
                str(data.get("waktu") or "") + "|" + data["nama"] + "|" +
                data["kode"] + "|" + str(data["jumlah"]) + "\n"
            )

def muat_barang_masuk():
    try:
        with open(lokasi_file("barang_masuk.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                data = baris.strip().split("|")
                try:
                    if len(data) == 6:   # format C#: nama|kode|jumlah|waktu|beli|jual
                        barang_masuk.append({
                            "waktu": data[3], "nama": data[0], "kode": data[1],
                            "jumlah": int(data[2])
                        })
                    elif len(data) == 4:
                        barang_masuk.append({
                            "waktu": data[0], "nama": data[1],
                            "kode": data[2], "jumlah": int(data[3])
                        })
                    elif len(data) == 3:
                        barang_masuk.append({
                            "waktu": "", "nama": data[0],
                            "kode": data[1], "jumlah": int(data[2])
                        })
                except ValueError:
                    pass
    except FileNotFoundError:
        pass

def barang_keluar_termasuk_kerugian(data):
    if "kerugian" in data:
        return bool(data["kerugian"])
    return "rusak" in str(data.get("alasan", "")).lower()

def simpan_barang_keluar():
    with open(lokasi_file("barang_keluar.txt"), "w", encoding="utf-8") as file:
        for data in barang_keluar:
            file.write(
                str(data.get("waktu") or "") + "|" + data["nama"] + "|" +
                data["kode"] + "|" + str(data["jumlah"]) + "|" + data["alasan"] + "|" +
                str(data.get("harga_beli") if data.get("harga_beli") is not None else "") + "|" +
                ("1" if barang_keluar_termasuk_kerugian(data) else "0") + "\n"
            )

def muat_barang_keluar():
    try:
        with open(lokasi_file("barang_keluar.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                data = baris.strip().split("|")
                try:
                    if len(data) == 7:
                        barang_keluar.append({
                            "waktu": data[0], "nama": data[1], "kode": data[2],
                            "jumlah": int(data[3]), "alasan": data[4],
                            "harga_beli": int(data[5]) if data[5] else None,
                            "kerugian": data[6] == "1"
                        })
                    elif len(data) == 6:
                        barang_keluar.append({
                            "waktu": data[0], "nama": data[1], "kode": data[2],
                            "jumlah": int(data[3]), "alasan": data[4],
                            "harga_beli": int(data[5]) if data[5] else None
                        })
                    elif len(data) == 5:   # format C#: nama|kode|jumlah|alasan|waktu
                        barang_keluar.append({
                            "waktu": data[4], "nama": data[0], "kode": data[1],
                            "jumlah": int(data[2]), "alasan": data[3],
                            "harga_beli": None
                        })
                    elif len(data) == 4:
                        barang_keluar.append({
                            "waktu": "", "nama": data[0], "kode": data[1],
                            "jumlah": int(data[2]), "alasan": data[3],
                            "harga_beli": None
                        })
                except ValueError:
                    pass
    except FileNotFoundError:
        pass

def simpan_stok_minimum():
    with open(lokasi_file("stok_minimum.txt"), "w", encoding="utf-8") as file:
        file.write(str(stok_minimum))

def muat_stok_minimum():
    try:
        with open(lokasi_file("stok_minimum.txt"), "r", encoding="utf-8") as file:
            batas = int(file.read().strip())
            if batas >= 0:
                return batas
    except (FileNotFoundError, ValueError):
        pass
    return 5

def simpan_kedaluwarsa():
    with open(lokasi_file("kedaluwarsa.txt"), "w", encoding="utf-8") as file:
        for kode, tanggal in tanggal_kedaluwarsa.items():
            milik = batch_dari(kode)
            nama = milik[0]["nama"] if milik else ""
            file.write(f"{kode}|{nama}|{tanggal}\n")

def muat_kedaluwarsa():
    try:
        with open(lokasi_file("kedaluwarsa.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                data = baris.strip().split("|")
                if len(data) == 3 and baca_tanggal(data[2]):
                    tanggal_kedaluwarsa[data[0]] = baca_tanggal(data[2])
                elif len(data) == 2 and baca_tanggal(data[1]):
                    tanggal_kedaluwarsa[data[0]] = baca_tanggal(data[1])
    except FileNotFoundError:
        pass

def simpan_riwayat_stok():
    with open(lokasi_file("riwayat_stok.txt"), "w", encoding="utf-8") as file:
        for data in riwayat_stok:
            file.write("|".join([
                data["waktu"], data["pengguna"], data["aksi"], data["kode"],
                data["nama"], str(data["sebelum"]), str(data["perubahan"]),
                str(data["sesudah"]), data["catatan"].replace("|", "/")
            ]) + "\n")

def muat_riwayat_stok():
    try:
        with open(lokasi_file("riwayat_stok.txt"), "r", encoding="utf-8") as file:
            for baris in file:
                data = baris.rstrip("\n").split("|", 8)
                if len(data) == 9:
                    try:
                        riwayat_stok.append({
                            "waktu": data[0], "pengguna": data[1], "aksi": data[2],
                            "kode": data[3], "nama": data[4],
                            "sebelum": int(data[5]), "perubahan": int(data[6]),
                            "sesudah": int(data[7]), "catatan": data[8]
                        })
                    except ValueError:
                        pass
    except FileNotFoundError:
        pass

def catat_perubahan_stok(kode, nama, aksi, sebelum, sesudah, catatan="-"):
    riwayat_stok.append({
        "waktu": stempel(), "pengguna": active_user_name or "Tidak diketahui",
        "aksi": aksi, "kode": kode, "nama": nama,
        "sebelum": sebelum, "perubahan": sesudah - sebelum, "sesudah": sesudah,
        "catatan": bersihkan(str(catatan)) or "-"
    })
    simpan_riwayat_stok()

def simpan_semua_data():
    simpan_users()
    simpan_barang()
    simpan_transaksi()
    simpan_barang_masuk()
    simpan_barang_keluar()
    simpan_stok_minimum()
    simpan_info_barang()
    simpan_kedaluwarsa()
    simpan_riwayat_stok()


# ==========================================
# INISIALISASI DATA
# ==========================================
users = {}
transaksi = []
barang_masuk = []
barang_keluar = []
data_barang = []          # LIST BATCH, bukan dict
info_barang = {}
tanggal_kedaluwarsa = {}
riwayat_stok = []
active_user_id = None
active_user_name = ""
stok_minimum = muat_stok_minimum()

muat_users()
muat_barang()
muat_info_barang()
muat_transaksi()
muat_barang_masuk()
muat_barang_keluar()
muat_kedaluwarsa()
muat_riwayat_stok()


# ==========================================
# HELPER BATCH
# ==========================================
def barang_aktif(barang):
    return barang.get("status", "aktif") == "aktif"

def batch_dari(kode):
    return [b for b in data_barang if b["kode"] == kode]

def total_stok(kode):
    return sum(b["stok"] for b in batch_dari(kode))

def daftar_kode():
    return list(dict.fromkeys(b["kode"] for b in data_barang))

def ringkas_barang():
    """Satu baris tampilan per kode, digabung dari semua batch-nya."""
    hasil = []
    for kode in daftar_kode():
        milik = batch_dari(kode)
        berstok = [b for b in milik if b["stok"] > 0]
        acuan = berstok[0] if berstok else milik[-1]
        hasil.append({
            "kode": kode, "nama": milik[0]["nama"],
            "harga_beli": acuan["harga_beli"], "harga_jual": acuan["harga_jual"],
            "stok": sum(b["stok"] for b in milik),
            "status": milik[0]["status"], "jumlah_batch": len(milik),
        })
    return hasil

def buat_kode_barang():
    terbesar = 0
    for b in data_barang:
        try:
            terbesar = max(terbesar, int(b["kode"][1:]))
        except ValueError:
            pass
    return "B" + str(terbesar + 1).zfill(3)

def restok(kode, jumlah, harga_beli, harga_jual, kadaluwarsa=None):
    """Harga sama -> gabung ke batch itu. Harga beda -> batch baru. Return True jika batch baru."""
    milik = batch_dari(kode)
    if not milik:
        return None
    sama = next((b for b in milik if b["stok"] > 0
                 and b["harga_beli"] == harga_beli
                 and b["harga_jual"] == harga_jual), None)
    if sama is not None:
        sama["stok"] += jumlah
        if kadaluwarsa:
            lama = tanggal_kedaluwarsa.get(kode)
            tanggal_kedaluwarsa[kode] = min(lama, kadaluwarsa) if lama else kadaluwarsa
        return False
    if not any(b["stok"] > 0 for b in milik):
        kosong = milik[-1]
        kosong["harga_beli"] = harga_beli
        kosong["harga_jual"] = harga_jual
        kosong["stok"] = jumlah
        if kadaluwarsa:
            tanggal_kedaluwarsa[kode] = kadaluwarsa
        return False
    baru = {"kode": kode, "nama": milik[0]["nama"], "harga_beli": harga_beli,
            "harga_jual": harga_jual, "stok": jumlah, "status": milik[0]["status"]}
    data_barang.insert(data_barang.index(milik[-1]) + 1, baru)
    if kadaluwarsa:
        tanggal_kedaluwarsa[kode] = kadaluwarsa
    return True

def ambil_stok(kode, jumlah, ambil):
    """FIFO. ambil=False hanya menghitung rincian. None jika stok tidak cukup."""
    hasil = []
    sisa = jumlah
    for b in batch_dari(kode):
        if sisa <= 0:
            break
        if b["stok"] <= 0:
            continue
        pakai = min(sisa, b["stok"])
        hasil.append({"kode": kode, "nama": b["nama"], "harga_beli": b["harga_beli"],
                      "harga_jual": b["harga_jual"], "jumlah": pakai})
        if ambil:
            b["stok"] -= pakai
        sisa -= pakai
    return None if sisa > 0 else hasil


# ==========================================
# PILIH BARANG (pencarian token Python dipertahankan)
# ==========================================
def pilih_barang(prompt, status=None):
    while True:
        kata = input(prompt).strip().lower()
        if kata == "0":
            return None
        if kata == "":
            print("Kata kunci tidak boleh kosong.")
            continue

        kandidat = []
        for b in ringkas_barang():
            if status == "aktif" and not barang_aktif(b):
                continue
            if status == "nonaktif" and barang_aktif(b):
                continue
            kandidat.append(b)

        for b in kandidat:
            if b["kode"].lower() == kata:
                return b

        kunci = kata.split()
        hasil = [b for b in kandidat
                 if all(k in (b["kode"] + " " + b["nama"]).lower() for k in kunci)]

        if not hasil:
            print(f"Tidak ada barang yang cocok dengan '{kata}'.")
            if not konfirmasi("Cari lagi?"):
                return None
            continue

        hasil.sort(key=lambda b: b["kode"])
        if len(hasil) == 1:
            return hasil[0]

        print(f"\nDitemukan {len(hasil)} barang untuk '{kata}':")
        cetak_tabel_barang(hasil, tampil_status=True)
        while True:
            pilih = input(f"Pilih nomor (1-{len(hasil)}, 0 untuk batal): ").strip()
            if pilih == "0":
                return None
            try:
                indeks = int(pilih) - 1
            except ValueError:
                print("Pilihan harus berupa angka.")
                continue
            if 0 <= indeks < len(hasil):
                return hasil[indeks]
            print("Nomor di luar jangkauan.")


# ==========================================
# AKUN
# ==========================================
def buat_id_user():
    while True:
        id_baru = str(random.randint(100000, 999999))
        if id_baru not in users:
            return id_baru

def input_password(prompt="Password: "):
    try:
        return getpass.getpass(prompt)
    except Exception:
        return input(prompt)

def daftar_akun(posisi_tetap=None):
    print("\n========================")
    print("      TAMBAHKAN AKUN")
    print("========================")
    id_user = buat_id_user()

    while True:
        nama_user = bersihkan(input("Nama: "))
        if nama_user:
            break
        print("Nama User tidak boleh kosong.")

    while True:
        password = bersihkan(input_password("Password: "))
        if len(password) < 8:
            print("Password minimal 8 karakter.")
            continue
        if not any(c.isdigit() for c in password):
            print("Password harus mengandung minimal 1 angka.")
            continue
        break

    if posisi_tetap:
        posisi = posisi_tetap
        print("Posisi: " + posisi + " (akun pertama otomatis menjadi Admin)")
    else:
        while True:
            posisi = input("Posisi (Admin/Kasir/Gudang): ").lower().strip()
            if posisi in ("admin", "kasir", "gudang"):
                break
            print("Posisi harus Admin, Kasir, atau Gudang.")

    if not konfirmasi(f"Simpan akun {nama_user} sebagai {posisi}?"):
        print("Pendaftaran dibatalkan.")
        return

    users[id_user] = {"Nama": nama_user, "Password": password,
                      "Posisi": posisi, "Status": "aktif"}
    simpan_users()
    print("\nPendaftaran berhasil!")
    print("ID USER :", id_user)
    print("ID USER ini dipakai untuk login")

def login():
    global active_user_id, active_user_name
    print("\n========================")
    print("         LOGIN")
    print("========================")
    if len(users) == 0:
        return "KOSONG"

    while True:
        login_id = input("ID User: ").strip()
        login_password = input_password("Password: ").strip()

        if login_id == "" or login_password == "":
            print("ID User dan Password tidak boleh kosong.")
        elif (login_id in users
              and users[login_id].get("Status", "aktif") == "aktif"
              and login_password == users[login_id]["Password"]):
            print("\nLogin berhasil!")
            print("Nama   :", users[login_id]["Nama"])
            print("Posisi :", users[login_id]["Posisi"])
            active_user_id = login_id
            active_user_name = users[login_id]["Nama"]
            return users[login_id]["Posisi"].lower()
        else:
            print("ID User atau Password salah.")

        if not konfirmasi("Coba lagi?"):
            return None

def main_menu():
    while True:
        print("\n========================")
        print("       MENU LOGIN")
        print("========================")
        print("1. Login")
        print("0. Keluar")
        pilihan = input("Pilih menu (0-1): ").strip()

        if pilihan == "1":
            status = login()
            if status == "KOSONG":
                print("Belum ada akun terdaftar. Buat akun Admin pertama.\n")
                daftar_akun(posisi_tetap="admin")
                continue
            elif status:
                print("Melanjutkan ke sistem sebagai " + str(status))
                return status
        elif pilihan == "0":
            print("Terima kasih!")
            return None
        else:
            print("Pilihan tidak valid.")


# ==========================================
# KELOLA DATA BARANG
# ==========================================
def tambah_barang():
    while True:
        tampilkan_barang()
        print("\n=== TAMBAH DATA BARANG ===")
        print("(Harga beli, harga jual, dan stok diisi lewat Kelola Stok -> Barang Masuk)")
        kode = buat_kode_barang()
        print(f"Kode Barang: {kode}")

        nama = bersihkan(input("Nama Barang (0 untuk kembali): ")).lower()
        if nama == "0":
            return
        if nama == "":
            print("Nama barang tidak boleh kosong.")
            continue
        if any(b["nama"].lower() == nama for b in data_barang):
            print("Barang sudah ada dalam data.")
            continue

        minimum = None
        teks_min = input("Stok minimum (kosong = ikut batas umum): ").strip()
        if teks_min:
            if not teks_min.isdigit():
                print("Stok minimum harus angka 0 atau lebih.")
                continue
            minimum = int(teks_min)

        supplier = bersihkan(input("Supplier (opsional): "))

        if not konfirmasi(f"Simpan barang {nama.title()} ({kode})?"):
            print("Dibatalkan.")
            continue

        data_barang.append({"kode": kode, "nama": nama.title(), "harga_beli": 0,
                            "harga_jual": 0, "stok": 0, "status": "aktif"})
        info_barang[kode] = {"stok_minimum": minimum, "supplier": supplier}
        simpan_barang()
        simpan_info_barang()
        print("Data berhasil ditambahkan! Isi harga & stok lewat Kelola Stok.")

        if not konfirmasi("Tambah barang lagi?"):
            break

def pilih_batch(kode):
    """Untuk edit: pilih batch mana kalau barang punya lebih dari satu."""
    milik = batch_dari(kode)
    if len(milik) == 1:
        return milik[0]
    print(f"\n{kode} punya {len(milik)} batch (urutan FIFO):")
    for i, b in enumerate(milik, 1):
        print(f"{i}. Beli {rupiah(b['harga_beli'])} | Jual {rupiah(b['harga_jual'])} | Stok {b['stok']}")
    while True:
        pilih = input(f"Pilih batch (1-{len(milik)}, 0 batal): ").strip()
        if pilih == "0":
            return None
        try:
            i = int(pilih) - 1
        except ValueError:
            print("Harus angka.")
            continue
        if 0 <= i < len(milik):
            return milik[i]
        print("Nomor di luar jangkauan.")

def nonaktifkan_barang():
    print("\n=== NONAKTIFKAN DATA BARANG ===")
    if not data_barang:
        print("Data barang masih kosong.")
        return
    tampilkan_barang()
    barang = pilih_barang("\nCari barang yang ingin dinonaktifkan (kode/nama, 0 kembali): ", status="aktif")
    if barang is None:
        return
    print("\nKode   :", barang["kode"])
    print("Barang :", barang["nama"])
    print("Stok   :", barang["stok"])
    print("Batch  :", barang["jumlah_batch"])

    if not konfirmasi("Yakin ingin menonaktifkan barang ini?"):
        print("Penonaktifan dibatalkan.")
        return
    for b in batch_dari(barang["kode"]):
        b["status"] = "nonaktif"
    simpan_barang()
    print("Data barang berhasil dinonaktifkan")

def aktifkan_barang():
    print("\n=== AKTIFKAN KEMBALI BARANG ===")
    nonaktif = [b for b in ringkas_barang() if not barang_aktif(b)]
    if not nonaktif:
        print("Tidak ada barang yang berstatus nonaktif.")
        return
    print("\nDaftar Barang Nonaktif:")
    cetak_tabel_barang(sorted(nonaktif, key=lambda b: b["kode"]))
    barang = pilih_barang("\nCari barang yang ingin diaktifkan (kode/nama, 0 kembali): ", status="nonaktif")
    if barang is None:
        return
    if not konfirmasi("Yakin ingin mengaktifkan barang ini?"):
        print("Pengaktifan dibatalkan.")
        return
    for b in batch_dari(barang["kode"]):
        b["status"] = "aktif"
    simpan_barang()
    print(f"Barang '{barang['nama']}' berhasil diaktifkan kembali")

def edit_barang():
    print("\n=== EDIT DATA BARANG ===")
    if not data_barang:
        print("Data barang masih kosong.")
        return
    tampilkan_barang()
    ringkas = pilih_barang("\nCari barang yang ingin diedit (kode/nama, 0 kembali): ")
    if ringkas is None:
        return
    kode = ringkas["kode"]
    batch = pilih_batch(kode)
    if batch is None:
        return
    info = info_barang.get(kode, {"stok_minimum": None, "supplier": ""})

    print("\nData saat ini:")
    print("Kode         :", kode)
    print("Nama         :", batch["nama"])
    print("Stok minimum :", info["stok_minimum"] if info["stok_minimum"] is not None else "(ikut batas umum)")
    print("Supplier     :", info["supplier"] or "-")
    print("Harga Beli   :", rupiah(batch["harga_beli"]))
    print("Harga Jual   :", rupiah(batch["harga_jual"]))
    print("Stok batch   :", batch["stok"])

    print("\nKosongkan jika tidak ingin diubah.")
    nama_baru = bersihkan(input("Nama baru        : "))
    teks_min = input("Stok minimum baru: ").strip()
    supplier_baru = bersihkan(input("Supplier baru    : "))
    beli_str = input("Harga beli baru  : ").strip()
    jual_str = input("Harga jual baru  : ").strip()
    stok_str = input("Stok batch baru  : ").strip()

    if nama_baru and any(b["nama"].lower() == nama_baru.lower() and b["kode"] != kode
                         for b in data_barang):
        print("Nama barang sudah dipakai barang lain.")
        return

    minimum = info["stok_minimum"]
    if teks_min:
        if not teks_min.isdigit():
            print("Stok minimum harus angka 0 atau lebih.")
            return
        minimum = int(teks_min)

    angka = {}
    for label, teks, lama in (("Harga beli", beli_str, batch["harga_beli"]),
                              ("Harga jual", jual_str, batch["harga_jual"]),
                              ("Stok", stok_str, batch["stok"])):
        if teks == "":
            angka[label] = lama
            continue
        try:
            nilai = int(teks)
        except ValueError:
            print(f"{label} harus berupa angka!")
            return
        if nilai < 0:
            print(f"{label} tidak boleh negatif.")
            return
        angka[label] = nilai

    if angka["Harga beli"] > angka["Harga jual"]:
        if not konfirmasi("Harga beli di atas harga jual, barang ini dijual rugi. Tetap simpan?"):
            return

    if not konfirmasi("Simpan perubahan?"):
        print("Dibatalkan.")
        return

    stok_sebelum = total_stok(kode)
    nama_final = nama_baru.title() if nama_baru else batch["nama"]
    for b in batch_dari(kode):
        b["nama"] = nama_final
    batch["harga_beli"] = angka["Harga beli"]
    batch["harga_jual"] = angka["Harga jual"]
    batch["stok"] = angka["Stok"]
    info_barang[kode] = {"stok_minimum": minimum,
                         "supplier": supplier_baru if supplier_baru else info["supplier"]}

    stok_sesudah = total_stok(kode)
    if stok_sesudah != stok_sebelum:
        catat_perubahan_stok(kode, nama_final, "Edit stok", stok_sebelum, stok_sesudah, "Edit data barang")
    simpan_barang()
    simpan_info_barang()
    print("\nData barang berhasil diedit!")

def kelola_data_barang():
    while True:
        print("\n=== KELOLA DATA BARANG ===")
        print("1. Tambah Data Barang")
        print("2. Nonaktifkan Data Barang")
        print("3. Aktifkan Barang")
        print("4. Edit Data Barang")
        print("0. Kembali")
        pilihan = input("Pilihan: ").strip()
        if pilihan == "1":
            tambah_barang()
        elif pilihan == "2":
            nonaktifkan_barang()
        elif pilihan == "3":
            aktifkan_barang()
        elif pilihan == "4":
            edit_barang()
        elif pilihan == "0":
            break
        else:
            print("Pilihan tidak tersedia.")


# ==========================================
# TAMPILAN & PENCARIAN
# ==========================================
def tampilkan_barang():
    print("\n=== DATA BARANG ===")
    daftar = sorted((b for b in ringkas_barang() if barang_aktif(b)), key=lambda b: b["kode"])
    if not daftar:
        print("Tidak ada data barang yang aktif.")
        return
    cetak_tabel_barang(daftar)

def menu_cari():
    while True:
        print("\n====================")
        print("     CARI BARANG")
        print("====================")
        print("Bisa kode, nama, atau sebagian nama.")
        print("Contoh: B006 / susu / kayu putih / putih kayu")
        kata = input("Kata kunci (0 untuk kembali): ").strip().lower()
        if kata == "0":
            break
        if kata == "":
            print("Kata kunci tidak boleh kosong.")
            continue
        kunci = kata.split()
        hasil = [b for b in ringkas_barang() if barang_aktif(b)
                 and all(k in (b["kode"] + " " + b["nama"]).lower() for k in kunci)]
        if hasil:
            hasil.sort(key=lambda b: (0 if b["kode"].lower() == kata else 1, b["kode"]))
            print(f"\nHasil pencarian: '{kata}'")
            cetak_tabel_barang(hasil)
        else:
            print(f"Tidak ada barang yang cocok dengan '{kata}'.")

def nilai_urut(barang, kunci):
    if kunci == "nama":
        return barang["nama"].lower()
    return barang[kunci]

def quick_sort(data, kunci="stok"):
    if len(data) <= 1:
        return data
    pivot = data[0]
    kiri, kanan = [], []
    for barang in data[1:]:
        if nilai_urut(barang, kunci) <= nilai_urut(pivot, kunci):
            kiri.append(barang)
        else:
            kanan.append(barang)
    return quick_sort(kiri, kunci) + [pivot] + quick_sort(kanan, kunci)

def sorting_barang():
    data = [b for b in ringkas_barang() if barang_aktif(b)]
    if not data:
        print("Tidak ada data barang aktif.")
        return
    print("\n=== QUICK SORT BARANG ===")
    print("1. Stok")
    print("2. Harga Jual")
    print("3. Abjad Nama Barang")
    pilihan = input("Pilih (1-3): ").strip()
    if pilihan == "1":
        kunci, judul = "stok", "STOK"
    elif pilihan == "2":
        kunci, judul = "harga_jual", "HARGA JUAL"
    elif pilihan == "3":
        kunci, judul = "nama", "ABJAD NAMA"
    else:
        print("Pilihan tidak tersedia.")
        return
    print("\nArah pengurutan:")
    print("1. Terkecil/A ke terbesar/Z")
    print("2. Terbesar/Z ke terkecil/A")
    arah = input("Pilih (1/2): ").strip()
    if arah not in ("1", "2"):
        print("Pilihan tidak tersedia.")
        return
    hasil = quick_sort(data, kunci)
    if arah == "2":
        hasil.reverse()
    arah_teks = "NAIK" if arah == "1" else "TURUN"
    print(f"\n=== HASIL SORTING (BERDASARKAN {judul}, {arah_teks}) ===")
    cetak_tabel_barang(hasil)


# ==========================================
# TRANSAKSI PENJUALAN (FIFO, konsumsi saat bayar)
# ==========================================
def hitung_rincian(keranjang):
    rincian = []
    for item in keranjang:
        potongan = ambil_stok(item["kode"], item["jumlah"], False)
        if potongan:
            rincian.extend(potongan)
    return rincian

def transaksi_penjualan():
    if not any(barang_aktif(b) for b in ringkas_barang()):
        print("Tidak ada barang aktif untuk dijual.")
        return

    keranjang = []
    while True:
        tampilkan_barang()
        print("\n--- Tambah Barang ke Keranjang ---")
        barang = pilih_barang("Cari barang (kode/nama, 0 selesai memilih): ", status="aktif")
        if barang is None:
            break

        kode = barang["kode"]
        sudah = sum(i["jumlah"] for i in keranjang if i["kode"] == kode)
        tersedia = total_stok(kode) - sudah
        print(f"Barang: {barang['nama']} | Harga: {rupiah(barang['harga_jual'])} | Sisa bisa dibeli: {tersedia}")
        if tersedia <= 0:
            print("Stok barang ini sudah habis di keranjang.")
        else:
            try:
                jumlah = int(input("Jumlah beli: "))
            except ValueError:
                print("Jumlah harus berupa angka.")
                jumlah = 0
            if jumlah <= 0:
                print("Jumlah tidak valid.")
            elif jumlah > tersedia:
                print("Stok tidak mencukupi.")
            else:
                ada = next((i for i in keranjang if i["kode"] == kode), None)
                if ada:
                    ada["jumlah"] += jumlah
                else:
                    keranjang.append({"kode": kode, "nama": barang["nama"], "jumlah": jumlah})
                print(f"-> {barang['nama']} (x{jumlah}) masuk keranjang.")

        if not konfirmasi("Tambah barang lain?"):
            break

    if not keranjang:
        print("Transaksi dibatalkan (Keranjang kosong).")
        return

    rincian = hitung_rincian(keranjang)
    total_belanja = sum(p["harga_jual"] * p["jumlah"] for p in rincian)

    print("\n============================")
    print("     RINGKASAN BELANJA")
    print("============================")
    for p in rincian:
        print(f"{p['nama']} x{p['jumlah']} @ {rupiah(p['harga_jual'])} = {rupiah(p['harga_jual'] * p['jumlah'])}")
    if len(rincian) > len(keranjang):
        print("(Harga berbeda per batch FIFO, jadi ada baris terpisah)")
    print("----------------------------")
    print(f"Total Bayar  : {rupiah(total_belanja)}")

    while True:
        try:
            bayar = int(input("Uang bayar (0 untuk batal): Rp"))
        except ValueError:
            print("Pembayaran harus berupa angka.")
            continue
        if bayar == 0:
            print("Transaksi dibatalkan. Stok tidak berubah.")
            return
        if bayar < total_belanja:
            print("Uang kurang, silakan masukkan jumlah yang pas/lebih.")
        else:
            break

    if not konfirmasi(f"Proses pembayaran {rupiah(total_belanja)}?"):
        print("Transaksi dibatalkan. Stok tidak berubah.")
        return

    waktu_sekarang = stempel()
    baris_baru = []
    for item in keranjang:
        sebelum = total_stok(item["kode"])
        potongan = ambil_stok(item["kode"], item["jumlah"], True)
        if potongan is None:
            print("Stok berubah, transaksi dibatalkan.")
            return
        for p in potongan:
            baris_baru.append({
                "waktu": waktu_sekarang, "nama": p["nama"], "kode": p["kode"],
                "jumlah": p["jumlah"], "total": p["harga_jual"] * p["jumlah"],
                "harga_beli": p["harga_beli"]
            })
        catat_perubahan_stok(item["kode"], item["nama"], "Penjualan",
                             sebelum, total_stok(item["kode"]), "Transaksi penjualan")

    transaksi.extend(baris_baru)
    simpan_barang()
    simpan_transaksi()

    print("\n============================")
    print("         SMK MART")
    print("============================")
    print(f"Waktu : {waktu_sekarang}")
    for p in rincian:
        print(f"{p['nama']} x{p['jumlah']} = {rupiah(p['harga_jual'] * p['jumlah'])}")
    print("----------------------------")
    print(f"Total Harga : {rupiah(total_belanja)}")
    print(f"Bayar       : {rupiah(bayar)}")
    print(f"Kembalian   : {rupiah(bayar - total_belanja)}")
    print("============================")


# ==========================================
# KELOLA STOK
# ==========================================
def kelola_stok():
    print("\n=== KELOLA STOK BARANG ===")
    if not data_barang:
        print("Data barang masih kosong.")
        return
    print("1. Barang Masuk (Restock)")
    print("2. Barang Keluar")
    print("0. Kembali")
    pilihan = input("Pilih (1/2/0): ").strip()
    if pilihan == "0":
        return
    if pilihan not in ("1", "2"):
        print("Pilihan tidak tersedia.")
        return

    tampilkan_barang()
    barang = pilih_barang("\nCari barang (kode/nama, 0 kembali): ", status="aktif")
    if barang is None:
        return
    kode = barang["kode"]
    print("\nKode   :", kode)
    print("Barang :", barang["nama"])
    print("Stok sekarang:", total_stok(kode))

    try:
        jumlah = int(input("Masukkan Jumlah: "))
    except ValueError:
        print("Jumlah harus berupa angka.")
        return
    if jumlah <= 0:
        print("Jumlah tidak valid.")
        return

    if pilihan == "1":
        terakhir = batch_dari(kode)[-1]
        print(f"\nHarga terakhir: beli {rupiah(terakhir['harga_beli'])} / jual {rupiah(terakhir['harga_jual'])}")
        try:
            beli_txt = input("Harga Beli  : ").strip()
            jual_txt = input("Harga Jual  : ").strip()
            harga_beli = int(beli_txt) if beli_txt else terakhir["harga_beli"]
            harga_jual = int(jual_txt) if jual_txt else terakhir["harga_jual"]
        except ValueError:
            print("Harga harus berupa angka.")
            return
        if harga_beli <= 0 or harga_jual <= 0:
            print("Harga beli dan harga jual harus lebih dari 0.")
            return
        if harga_beli > harga_jual:
            if not konfirmasi("Harga beli di atas harga jual, barang ini dijual rugi. Tetap catat?"):
                return

        kadaluwarsa = None
        teks = input("Tanggal kedaluwarsa (dd/MM/yyyy, boleh kosong): ").strip()
        if teks:
            kadaluwarsa = baca_tanggal(teks)
            if kadaluwarsa is None:
                print("Format tanggal tidak dikenali. Contoh: 31/12/2026.")
                return
            if kadaluwarsa < datetime.now().strftime("%Y-%m-%d"):
                if not konfirmasi("Tanggal kedaluwarsa sudah lewat. Tetap catat?"):
                    return

        if not konfirmasi(f"Catat {jumlah} unit masuk untuk {barang['nama']}?"):
            print("Dibatalkan.")
            return

        sebelum = total_stok(kode)
        batch_baru = restok(kode, jumlah, harga_beli, harga_jual, kadaluwarsa)
        simpan_barang()
        if kadaluwarsa:
            simpan_kedaluwarsa()
        barang_masuk.append({"waktu": stempel(), "nama": barang["nama"],
                             "kode": kode, "jumlah": jumlah})
        simpan_barang_masuk()
        catat_perubahan_stok(kode, barang["nama"], "Barang masuk",
                             sebelum, total_stok(kode), "Penambahan stok")
        print("Barang masuk berhasil dicatat.")
        if batch_baru:
            print("Harga berbeda dari stok sebelumnya -> dicatat sebagai batch terpisah.")

    else:
        if jumlah > total_stok(kode):
            print("Stok tidak mencukupi.")
            return
        print("\nPilih alasan barang keluar:")
        print("1. Rusak\n2. Kedaluwarsa\n3. Hilang\n4. Digunakan untuk operasional")
        print("5. Retur ke supplier\n6. Donasi / promosi\n7. Alasan lainnya")
        pilihan_alasan = input("Pilih alasan (1-7): ").strip()
        daftar_alasan = {"1": "Rusak", "2": "Kedaluwarsa", "3": "Hilang",
                         "4": "Digunakan untuk operasional", "5": "Retur ke supplier",
                         "6": "Donasi / promosi"}
        if pilihan_alasan in daftar_alasan:
            alasan = daftar_alasan[pilihan_alasan]
        elif pilihan_alasan == "7":
            alasan = bersihkan(input("Tuliskan alasan barang keluar: "))
            if alasan == "":
                print("Alasan tidak boleh kosong.")
                return
        else:
            print("Pilihan alasan tidak tersedia.")
            return

        termasuk_kerugian = konfirmasi("Apakah barang keluar ini dihitung sebagai kerugian?")
        if not konfirmasi(f"Catat {jumlah} unit keluar untuk {barang['nama']}?"):
            print("Dibatalkan.")
            return

        sebelum = total_stok(kode)
        potongan = ambil_stok(kode, jumlah, True)
        if potongan is None:
            print("Stok tidak mencukupi.")
            return
        modal = sum(p["harga_beli"] * p["jumlah"] for p in potongan)
        harga_rata = round(modal / jumlah) if jumlah else 0

        barang_keluar.append({"waktu": stempel(), "nama": barang["nama"], "kode": kode,
                              "jumlah": jumlah, "alasan": alasan,
                              "harga_beli": harga_rata, "kerugian": termasuk_kerugian})
        simpan_barang()
        simpan_barang_keluar()
        catat_perubahan_stok(kode, barang["nama"], "Barang keluar",
                             sebelum, total_stok(kode), alasan)
        if termasuk_kerugian:
            print("Barang keluar dicatat sebagai kerugian pada laporan laba/rugi.")
        else:
            print("Barang keluar dicatat tanpa mengurangi laba/rugi.")

    print("Stok sekarang:", total_stok(kode))


# ==========================================
# PERINGATAN STOK MINIMUM (per barang)
# ==========================================
def peringatan_stok():
    global stok_minimum
    print("\n=== PERINGATAN STOK MINIMUM ===")
    if not data_barang:
        print("Data barang masih kosong.")
        return
    print("Batas umum saat ini:", stok_minimum)
    print("(Batas per barang diatur di Kelola Data Barang -> Edit)")
    if konfirmasi("Ubah batas umum?"):
        try:
            batas_baru = int(input("Masukkan batas umum baru: "))
            if batas_baru < 0:
                print("Batas stok tidak boleh kurang dari 0.")
                return
        except ValueError:
            print("Input batas harus berupa angka.")
            return
        stok_minimum = batas_baru
        simpan_stok_minimum()
        print("Batas umum berhasil disimpan.")

    menipis = [b for b in ringkas_barang()
               if barang_aktif(b) and b["stok"] <= batas_minimum(b["kode"])]
    if menipis:
        print("\nBarang yang mencapai batas minimumnya:")
        cetak_tabel_barang(sorted(menipis, key=lambda b: b["stok"]))
        for b in sorted(menipis, key=lambda x: x["stok"]):
            print(f"- {b['nama']} ({b['kode']}): stok {b['stok']} / batas {batas_minimum(b['kode'])}")
    else:
        print("Tidak ada barang yang mencapai batas stok minimum.")


# ==========================================
# KEDALUWARSA
# ==========================================
def kelola_kedaluwarsa():
    while True:
        print("\n=== KELOLA TANGGAL KEDALUWARSA ===")
        print("1. Atur tanggal kedaluwarsa barang")
        print("2. Lihat peringatan kedaluwarsa")
        print("0. Kembali")
        pilih = input("Pilihan: ").strip()
        if pilih == "0":
            return
        if pilih == "2":
            peringatan_kedaluwarsa()
            continue
        if pilih != "1":
            print("Pilihan tidak tersedia.")
            continue
        barang = pilih_barang("Cari barang (kode/nama, 0 kembali): ")
        if barang is None:
            continue
        tanggal = baca_tanggal(input("Tanggal kedaluwarsa (dd/MM/yyyy atau YYYY-MM-DD): "))
        if tanggal is None:
            print("Format tanggal tidak valid.")
            continue
        if not konfirmasi("Simpan tanggal kedaluwarsa ini?"):
            continue
        tanggal_kedaluwarsa[barang["kode"]] = tanggal
        simpan_kedaluwarsa()
        print("Tanggal kedaluwarsa berhasil disimpan.")

def peringatan_kedaluwarsa():
    hari_ini = datetime.now().date()
    ada = False
    print("\n=== PERINGATAN KEDALUWARSA (30 HARI) ===")
    for kode, tanggal_teks in sorted(tanggal_kedaluwarsa.items()):
        milik = batch_dari(kode)
        if not milik:
            continue
        try:
            tanggal = datetime.strptime(tanggal_teks, "%Y-%m-%d").date()
        except ValueError:
            continue
        sisa = (tanggal - hari_ini).days
        if sisa <= 30:
            ada = True
            if sisa < 0:
                status = "SUDAH KEDALUWARSA"
            elif sisa == 0:
                status = "KEDALUWARSA HARI INI"
            else:
                status = f"{sisa} hari lagi"
            print(f"{kode} | {milik[0]['nama']} | {tanggal_teks} | {status}")
    if not ada:
        print("Tidak ada barang yang kedaluwarsa dalam 30 hari ke depan.")


# ==========================================
# LAPORAN
# ==========================================
def laporan_penjualan():
    print("\n=== LAPORAN PENJUALAN BERDASARKAN RANGE TANGGAL ===")
    if not transaksi:
        print("Belum ada transaksi.")
        return
    try:
        tanggal_awal = datetime.strptime(input("Tanggal awal (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
        tanggal_akhir = datetime.strptime(input("Tanggal akhir (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
    except ValueError:
        print("Format tanggal salah. Gunakan YYYY-MM-DD.")
        return
    if tanggal_awal > tanggal_akhir:
        print("Tanggal awal tidak boleh melewati tanggal akhir.")
        return

    data_filter = []
    for data in transaksi:
        try:
            tanggal = datetime.strptime(data["waktu"], "%Y-%m-%d %H:%M:%S").date()
        except ValueError:
            continue
        if tanggal_awal <= tanggal <= tanggal_akhir:
            data_filter.append(data)
    if not data_filter:
        print("Tidak ada transaksi pada rentang tanggal tersebut.")
        return

    lebar_nama = max(len("Barang"), max(len(d["nama"]) for d in data_filter))
    lebar_total = max(len("Total"), max(len(rupiah(d["total"])) for d in data_filter))
    header = (f"{'Waktu':<19} | {'Kode':<6} | {'Barang':<{lebar_nama}} | "
              f"{'Jml':>4} | {'Total':>{lebar_total}}")
    garis = "-" * len(header)
    print(f"\nPeriode: {tanggal_awal} s/d {tanggal_akhir}")
    print(garis); print(header); print(garis)
    total_penjualan = 0
    for data in data_filter:
        print(f"{data['waktu']:<19} | {data['kode']:<6} | {data['nama']:<{lebar_nama}} | "
              f"{data['jumlah']:>4} | {rupiah(data['total']):>{lebar_total}}")
        total_penjualan += data["total"]
    print(garis)
    print(f"Total penjualan: {rupiah(total_penjualan)}")

def laporan_laba_rugi():
    print("\n=== LAPORAN LABA/RUGI BERDASARKAN RANGE TANGGAL ===")
    if not transaksi and not barang_keluar:
        print("Belum ada transaksi penjualan atau barang keluar.")
        return
    try:
        tanggal_awal = datetime.strptime(input("Tanggal awal (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
        tanggal_akhir = datetime.strptime(input("Tanggal akhir (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
    except ValueError:
        print("Format tanggal salah. Gunakan YYYY-MM-DD.")
        return
    if tanggal_awal > tanggal_akhir:
        print("Tanggal awal tidak boleh melewati tanggal akhir.")
        return

    transaksi_filter = []
    for data in transaksi:
        try:
            tanggal = datetime.strptime(data["waktu"], "%Y-%m-%d %H:%M:%S").date()
        except (ValueError, KeyError, TypeError):
            continue
        if tanggal_awal <= tanggal <= tanggal_akhir:
            transaksi_filter.append(data)

    kerugian_filter = []
    tanpa_tanggal = 0
    for data in barang_keluar:
        if not barang_keluar_termasuk_kerugian(data):
            continue
        if not data.get("waktu"):
            tanpa_tanggal += 1
            continue
        try:
            tanggal = datetime.strptime(data["waktu"], "%Y-%m-%d %H:%M:%S").date()
        except (ValueError, TypeError):
            tanpa_tanggal += 1
            continue
        if tanggal_awal <= tanggal <= tanggal_akhir:
            kerugian_filter.append(data)

    if not transaksi_filter and not kerugian_filter:
        print("Tidak ada transaksi atau kerugian pada rentang tanggal tersebut.")
        if tanpa_tanggal:
            print(f"Catatan: {tanpa_tanggal} catatan barang keluar lama tidak punya tanggal.")
        return

    total_pendapatan = total_modal = jumlah_item = transaksi_estimasi = 0
    for data in transaksi_filter:
        jumlah = data.get("jumlah", 0)
        pendapatan = data.get("total", 0)
        harga_beli = data.get("harga_beli")
        if data.get("modal_estimasi"):
            transaksi_estimasi += 1
        if jumlah <= 0 or pendapatan < 0 or harga_beli is None or harga_beli < 0:
            print("Peringatan: data transaksi " + str(data.get("kode", "-")) + " tidak valid, dilewati.")
            continue
        total_pendapatan += pendapatan
        total_modal += harga_beli * jumlah
        jumlah_item += 1

    total_kerugian = jumlah_barang_kerugian = tanpa_modal = 0
    for data in kerugian_filter:
        jumlah = data.get("jumlah", 0)
        harga_beli = data.get("harga_beli")
        if harga_beli is None:
            milik = batch_dari(data.get("kode", ""))
            harga_beli = milik[0]["harga_beli"] if milik else None
        if jumlah <= 0 or harga_beli is None or harga_beli < 0:
            tanpa_modal += 1
            continue
        total_kerugian += harga_beli * jumlah
        jumlah_barang_kerugian += jumlah

    laba = total_pendapatan - total_modal - total_kerugian
    print(f"\nPeriode: {tanggal_awal} s/d {tanggal_akhir}")
    print("-" * 48)
    print(f"Jumlah item penjualan : {jumlah_item}")
    print(f"Total Pendapatan      : {rupiah(total_pendapatan)}")
    print(f"Modal barang terjual  : {rupiah(total_modal)}")
    print(f"Barang keluar merugikan : {jumlah_barang_kerugian}")
    print(f"Total kerugian        : {rupiah(total_kerugian)}")
    print("-" * 48)
    if laba > 0:
        print(f"LABA                  : {rupiah(laba)}")
    elif laba < 0:
        print(f"RUGI                  : {rupiah(abs(laba))}")
    else:
        print("IMPAS                 : Rp0")
    if transaksi_estimasi:
        print(f"Catatan: {transaksi_estimasi} item transaksi lama pakai estimasi harga beli.")
    if tanpa_tanggal:
        print(f"Catatan: {tanpa_tanggal} catatan barang keluar lama tanpa tanggal, tidak masuk periode.")
    if tanpa_modal:
        print(f"Peringatan: {tanpa_modal} catatan barang keluar tanpa data modal, dilewati.")

def laporan_gudang():
    print("\n=== LAPORAN STOK ===")
    if not data_barang:
        print("Data barang masih kosong.")
    else:
        cetak_tabel_barang(sorted(ringkas_barang(), key=lambda b: b["kode"]), tampil_status=True)

    print("\n=== BARANG MASUK ===")
    if not barang_masuk:
        print("Belum ada barang masuk.")
    else:
        lebar = max(len(d["nama"]) for d in barang_masuk)
        for data in barang_masuk:
            print(f"{(data.get('waktu') or '-'):<19} | {data['kode']:<6} | "
                  f"{data['nama']:<{lebar}} | Jumlah: {data['jumlah']}")

    print("\n=== BARANG KELUAR ===")
    if not barang_keluar:
        print("Belum ada barang keluar.")
    else:
        lebar = max(len(d["nama"]) for d in barang_keluar)
        for data in barang_keluar:
            print(f"{(data.get('waktu') or '-'):<19} | {data['kode']:<6} | "
                  f"{data['nama']:<{lebar}} | Jumlah: {data['jumlah']:<5} | Alasan: {data['alasan']}")


# ==========================================
# USER
# ==========================================
def tampilkan_user():
    print("\n=== DAFTAR USER ===")
    if not users:
        print("Belum ada user.")
        return
    i = max([len(k) for k in users] + [len("ID User")])
    n = max([len(d["Nama"]) for d in users.values()] + [len("Nama")])
    header = f"{'ID User':<{i}} | {'Nama':<{n}} | {'Posisi':<8} | Status"
    print("-" * len(header)); print(header); print("-" * len(header))
    for id_user, data in users.items():
        print(f"{id_user:<{i}} | {data['Nama']:<{n}} | {data['Posisi']:<8} | {data.get('Status', 'aktif')}")
    print("-" * len(header))

def edit_user():
    global active_user_name
    print("\n=== EDIT DATA USER ===")
    if not users:
        print("Belum ada user yang dapat diedit.")
        return
    tampilkan_user()
    id_user = input("Masukkan ID User yang ingin diedit (0 kembali): ").strip()
    if id_user == "0":
        return
    if id_user not in users:
        print("ID User tidak ditemukan.")
        return
    data = users[id_user]
    print("\nData saat ini:")
    print("ID User :", id_user)
    print("Nama    :", data["Nama"])
    print("Posisi  :", data["Posisi"])
    print("Status  :", data.get("Status", "aktif"))

    print("\nKosongkan input jika tidak ingin mengubah data.")
    nama_baru = bersihkan(input("Nama baru     : "))
    password_baru = bersihkan(input_password("Password baru : ")).strip()
    posisi_baru = input("Posisi baru (admin/kasir/gudang): ").lower().strip()
    status_baru = input("Status baru (aktif/nonaktif): ").lower().strip()

    if password_baru and (len(password_baru) < 8 or not any(c.isdigit() for c in password_baru)):
        print("Password harus minimal 8 karakter dan mengandung minimal 1 angka.")
        return
    if posisi_baru and posisi_baru not in ("admin", "kasir", "gudang"):
        print("Posisi hanya boleh admin, kasir, atau gudang.")
        return
    if status_baru and status_baru not in ("aktif", "nonaktif"):
        print("Status hanya boleh aktif atau nonaktif.")
        return
    if id_user == active_user_id and posisi_baru and posisi_baru != "admin":
        print("Posisi akun Admin yang sedang digunakan tidak dapat diubah.")
        return
    if id_user == active_user_id and status_baru == "nonaktif":
        print("Akun yang sedang digunakan tidak dapat dinonaktifkan.")
        return
    if not konfirmasi("Simpan perubahan user ini?"):
        print("Dibatalkan.")
        return

    if nama_baru:
        data["Nama"] = nama_baru
    if password_baru:
        data["Password"] = password_baru
    if posisi_baru:
        data["Posisi"] = posisi_baru
    if status_baru:
        data["Status"] = status_baru
    data.setdefault("Status", "aktif")
    simpan_users()
    if id_user == active_user_id:
        active_user_name = data["Nama"]
    print("Data user berhasil diperbarui.")
    print("ID User tetap:", id_user)


# ==========================================
# SUBMENU
# ==========================================
def menu_tampilan_barang():
    while True:
        print("\n=== TAMPILAN BARANG ===")
        print("1. Tampilkan Semua Barang")
        print("2. Cari Barang")
        print("3. Urutkan Barang (Sorting)")
        print("0. Kembali")
        pilihan = input("Pilihan: ").strip()
        if pilihan == "1":
            tampilkan_barang()
        elif pilihan == "2":
            menu_cari()
        elif pilihan == "3":
            sorting_barang()
        elif pilihan == "0":
            break
        else:
            print("Pilihan tidak tersedia.")

def menu_laporan():
    while True:
        print("\n=== LAPORAN ===")
        print("1. Laporan Penjualan")
        print("2. Laporan Laba/Rugi")
        print("3. Laporan Stok dan Aktivitas Gudang")
        print("0. Kembali")
        pilihan = input("Pilihan: ").strip()
        if pilihan == "1":
            laporan_penjualan()
        elif pilihan == "2":
            laporan_laba_rugi()
        elif pilihan == "3":
            laporan_gudang()
        elif pilihan == "0":
            break
        else:
            print("Pilihan tidak tersedia.")

def menu_kelola_user():
    while True:
        print("\n=== KELOLA USER ===")
        print("1. Tampilkan User")
        print("2. Daftarkan Akun")
        print("3. Edit User")
        print("0. Kembali")
        pilihan = input("Pilihan: ").strip()
        if pilihan == "1":
            tampilkan_user()
        elif pilihan == "2":
            daftar_akun()
        elif pilihan == "3":
            edit_user()
        elif pilihan == "0":
            break
        else:
            print("Pilihan tidak tersedia.")

def dashboard_statistik():
    aktif = [b for b in ringkas_barang() if barang_aktif(b)]
    jumlah_transaksi = len(set(d.get("waktu") for d in transaksi if d.get("waktu")))
    pendapatan = sum(d.get("total", 0) for d in transaksi)
    modal = sum(d.get("harga_beli", 0) * d.get("jumlah", 0) for d in transaksi)
    kerugian = 0
    for d in barang_keluar:
        if barang_keluar_termasuk_kerugian(d):
            harga = d.get("harga_beli")
            if harga is None:
                milik = batch_dari(d.get("kode", ""))
                harga = milik[0]["harga_beli"] if milik else 0
            kerugian += (harga or 0) * d.get("jumlah", 0)
    laba = pendapatan - modal - kerugian
    menipis = [b for b in aktif if b["stok"] <= batas_minimum(b["kode"])]

    print("\n=========== DASHBOARD SMK MART (SEPANJANG WAKTU) ===========")
    print(f"Jumlah jenis barang aktif : {len(aktif)}")
    print(f"Total unit stok           : {sum(b['stok'] for b in aktif)}")
    print(f"Total batch tercatat      : {len(data_barang)}")
    print(f"Jumlah transaksi          : {jumlah_transaksi}")
    print(f"Total pendapatan          : {rupiah(pendapatan)}")
    print(f"Kerugian barang keluar    : {rupiah(kerugian)}")
    print(f"Perkiraan laba/rugi       : {rupiah(laba) if laba >= 0 else '-' + rupiah(abs(laba))}")
    print(f"Barang stok menipis       : {len(menipis)}")
    print("------------------------------------------------------------")
    for b in sorted(menipis, key=lambda x: x["stok"]):
        print(f"- {b['nama']} ({b['kode']}): stok {b['stok']} / batas {batas_minimum(b['kode'])}")
    print("============================================================\n")


# ==========================================
# PROGRAM UTAMA
# ==========================================
posisi = main_menu()

if posisi is not None:
    print("\n========================")
    print("        SMK MART")
    print("========================")

    try:
        while True:
            if posisi == "admin":
                print("\n=== ADMIN ===")
                print("1. Kelola Data Barang")
                print("2. Tampilan Barang")
                print("3. Kelola Stok Barang")
                print("4. Transaksi Penjualan")
                print("5. Laporan")
                print("6. Peringatan Stok Minimum")
                print("7. Kelola User")
                print("8. Dashboard Statistik")
                print("9. Kelola Kedaluwarsa")
                print("10. Log Out Akun")
                print("0. Keluar")
                pilihan = input("Pilih menu: ").strip()

                if pilihan == "1":
                    kelola_data_barang()
                elif pilihan == "2":
                    menu_tampilan_barang()
                elif pilihan == "3":
                    kelola_stok()
                elif pilihan == "4":
                    transaksi_penjualan()
                elif pilihan == "5":
                    menu_laporan()
                elif pilihan == "6":
                    peringatan_stok()
                elif pilihan == "7":
                    menu_kelola_user()
                elif pilihan == "8":
                    dashboard_statistik()
                elif pilihan == "9":
                    kelola_kedaluwarsa()
                elif pilihan == "10":
                    if konfirmasi("Yakin ingin log out?"):
                        simpan_semua_data()
                        posisi = main_menu()
                        if posisi is None:
                            break
                elif pilihan == "0":
                    if konfirmasi("Yakin ingin keluar dari program?"):
                        simpan_semua_data()
                        print("Program Selesai")
                        break
                else:
                    print("Pilihan tidak tersedia.")

            elif posisi == "kasir":
                print("\n=== KASIR ===")
                print("1. Tampilan Barang")
                print("2. Transaksi Penjualan")
                print("3. Dashboard Statistik")
                print("4. Log Out Akun")
                print("0. Keluar")
                pilihan = input("Pilih menu: ").strip()

                if pilihan == "1":
                    menu_tampilan_barang()
                elif pilihan == "2":
                    transaksi_penjualan()
                elif pilihan == "3":
                    dashboard_statistik()
                elif pilihan == "4":
                    if konfirmasi("Yakin ingin log out?"):
                        simpan_semua_data()
                        posisi = main_menu()
                        if posisi is None:
                            break
                elif pilihan == "0":
                    if konfirmasi("Yakin ingin keluar dari program?"):
                        simpan_semua_data()
                        print("Program Selesai")
                        break
                else:
                    print("Pilihan tidak tersedia")

            elif posisi == "gudang":
                print("\n=== GUDANG ===")
                print("1. Tampilan Barang")
                print("2. Kelola Stok Barang")
                print("3. Peringatan Stok Minimum")
                print("4. Laporan Stok dan Aktivitas Gudang")
                print("5. Dashboard Statistik")
                print("6. Kelola Kedaluwarsa")
                print("7. Log Out Akun")
                print("0. Keluar")
                pilihan = input("Pilih Menu: ").strip()

                if pilihan == "1":
                    menu_tampilan_barang()
                elif pilihan == "2":
                    kelola_stok()
                elif pilihan == "3":
                    peringatan_stok()
                elif pilihan == "4":
                    laporan_gudang()
                elif pilihan == "5":
                    dashboard_statistik()
                elif pilihan == "6":
                    kelola_kedaluwarsa()
                elif pilihan == "7":
                    if konfirmasi("Yakin ingin log out?"):
                        simpan_semua_data()
                        posisi = main_menu()
                        if posisi is None:
                            break
                elif pilihan == "0":
                    if konfirmasi("Yakin ingin keluar dari program?"):
                        simpan_semua_data()
                        print("Program Selesai")
                        break
                else:
                    print("Pilihan tidak tersedia")

            else:
                print("Posisi akun tidak dikenali.")
                posisi = main_menu()
                if posisi is None:
                    break

    except KeyboardInterrupt:
        simpan_semua_data()
        print("\nProgram dihentikan. Data disimpan.")
    except Exception as e:
        simpan_semua_data()
        print(f"\nTerjadi kesalahan: {type(e).__name__}: {e}")
        print("Data sudah disimpan. Laporkan error ini ke pengembang.")