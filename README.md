# 🎟️ Soccer Match Ticket Booking System (Microservices Architecture)

Aplikasi manajemen dan pemesanan tiket pertandingan sepak bola berbasis arsitektur **Microservices**. Sistem ini memisahkan tanggung jawab pengelolaan event, proses booking, serta sistem pembayaran ke dalam service terpisah menggunakan **FastAPI**, sementara antarmuka pengguna dibangun secara interaktif menggunakan **Streamlit** dan **Plotly Express**.

---

## 📁 Struktur Arsitektur & Peran Service

Proyek ini terbagi menjadi 4 komponen utama yang saling berkomunikasi melalui protokol HTTP/REST API:

1. **Frontend Service (Streamlit):** Antarmuka utama tempat pengguna memilih pertandingan, menentukan tribun, menginput nama, melihat simulasi kode QR pembayaran, serta memantau grafik penjualan.
2. **Event Service (FastAPI - Port `8001`):** Mengelola master data pertandingan, harga dasar tiket, serta mengamankan perubahan stok menggunakan mekanisme `asyncio.Lock` untuk mencegah *race condition*.
3. **Booking Service (FastAPI - Port `8002`):** Memproses logika reservasi, menghitung kalkulasi harga berdasarkan harga dasar dan jenis tribun, serta berinteraksi langsung dengan Event Service untuk memvalidasi stok.
4. **Payment Service (FastAPI - Port `8003`):** Menangani pembuatan ID pembayaran, kalkulasi status bayar, serta melakukan generasi otomatis QR Code berbasis Base64 PNG.

---

## 📊 Spesifikasi Modul & Alur Data

### 1. Master Data Pertandingan (Event Service)
Data pertandingan sepak bola yang tersedia di dalam sistem meliputi data harga dasar dan stok awal sebagai berikut:
* `EVT001`: 🔥 Persis Solo vs Manchester United (Harga Dasar: Rp75.000)
* `EVT002`: Persib Bandung vs Arema FC (Harga Dasar: Rp60.000)
* `EVT003`: Bali United vs PSM Makassar (Harga Dasar: Rp50.000)

### 2. Komponen Harga & Distribusi Kursi Tribun
Setiap pertandingan dialokasikan kuota total sebanyak **1.000 tiket** yang didistribusikan secara otomatis berdasarkan persentase kelas:

| Kelas Tribun | Distribusi Kuota | Tambahan Biaya (*Surcharge*) |
| :--- | :--- | :--- |
| **VIP** | 8.5% dari total kuota | Rp500.000 |
| **Barat** | 20% dari total kuota | Rp300.000 |
| **Timur** | 30% dari total kuota | Rp250.000 |
| **Utara / Selatan** | Sisa kuota tersedia | Rp150.000 |

> **Rumus Kalkulasi Biaya:**
> $$\text{Total Harga} = (\text{Harga Dasar} + \text{Biaya Surcharge Tribun}) \times \text{Jumlah Tiket}$$

---

## 🔌 Dokumentasi REST API (End-points)

### Event Service (`http://localhost:8001`)
* `GET /events` : Mengambil daftar seluruh pertandingan.
* `GET /events/{event_id}` : Melihat detail satu pertandingan tertentu.
* `POST /events/{event_id}/reduce_stock` : Mengurangi stok tiket (dilindungi kunci asinkron).
* `POST /events/{event_id}/increase_stock` : Mengembalikan stok tiket saat booking dibatalkan.

### Booking Service (`http://localhost:8002`)
* `POST /bookings` : Membuat data reservasi tiket baru.
* `GET /bookings` : Mengambil seluruh data riwayat booking terkonfirmasi.
* `DELETE /bookings/{booking_id}` : Membatalkan booking dan melakukan *restock* otomatis pada Event Service.

### Payment Service (`http://localhost:8003`)
* `GET /payments` : Menampilkan seluruh logs transaksi pembayaran.
* `POST /payments` : Membuat kode pembayaran baru dan menghasilkan QR code Base64.
* `GET /payments/{payment_id}` : Melakukan pengecekan status bayar.

---

## 📸 Dokumentasi Antarmuka & JSON Output

Berikut adalah referensi visual dari sistem yang sedang berjalan:

### 1. Tampilan Aplikasi Utama (Streamlit)
Pengguna dapat memilih tribun, menentukan jumlah tiket, dan menginput nama pemesan melalui modul interaktif yang responsif.
![Streamlit Interface](1Streamlit.png)

### 2. Visualisasi Grafik Penjualan
Sistem secara otomatis menampilkan diagram lingkaran (*pie chart*) distribusi tiket yang terjual per tribun serta riwayat log pemesanan lokal.
![Streamlit Charts](1Streamlit2.png)

### 3. Response Data Microservices (JSON)
* **Event Service (`/events`):**
  ![Event Service JSON](1Events.png)
* **Booking Service (`/bookings`):**
  ![Booking Service JSON](1Bookings.png)
* **Payment Service (`/payments`):**
  ![Payment Service JSON](1Payment.png)

---

## 🚀 Panduan Instalasi dan Menjalankan Proyek

### 1. Prasyarat Sistem
Pastikan Anda menggunakan Python 3.8+ dan menginstal pustaka yang diperlukan:
```bash
pip install fastapi uvicorn streamlit pandas plotly requests qrcode pillow Pydantic
