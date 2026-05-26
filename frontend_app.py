import datetime
import pandas as pd
import streamlit as st
import plotly.express as px
import requests
import base64
from PIL import Image
import io

st.set_page_config(page_title="Pemesanan Tiket Bola", page_icon="✨", layout="centered")

st.markdown("""
    <style>
        .highlight-box {
            background: linear-gradient(90deg, #ff5733, #ff8d1a);
            padding: 1rem;
            border-radius: 10px;
            color: white;
            font-size: 1.2rem;
            font-weight: bold;
            text-align: center;
            margin-bottom: 20px;
        }
        .match-title {
            font-size: 2rem;
            font-weight: 700;
            text-align: center;
            color: #ff4d00;
        }
        .section {
            margin-top: 40px;
        }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_events():
    try:
        res = requests.get("http://localhost:8001/events")
        res.raise_for_status()
        data = res.json()
        if not isinstance(data, dict):
            st.error("Format data events tidak valid dari Event Service.")
            return {}
        return data
    except Exception as e:
        st.error(f"Gagal memuat event dari Event Service: {e}")
        return {}

raw_events = load_events()

jadwal_pertandingan = []
for eid, event in raw_events.items():
    jadwal_pertandingan.append({
        "match_id": eid,
        "nama": event["nama"],
        "tanggal": datetime.date.today(),
        "lokasi": "Stadion Default",
        "jam": "19:00 WIB",
        "tiket": 1000,  # SETIAP PERTANDINGAN 1000 TIKET
        "harga": event["harga"]
    })

def distribusi_stok(total):
    stok = {
        "VIP": int(total * 0.085),
        "Barat": int(total * 0.2),
        "Timur": int(total * 0.3),
    }
    stok["Utara / Selatan"] = total - sum(stok.values())
    return stok

if "penjualan" not in st.session_state:
    st.session_state.penjualan = {
        match["match_id"]: {
            "VIP": 0,
            "Barat": 0,
            "Timur": 0,
            "Utara / Selatan": 0
        } for match in jadwal_pertandingan
    }

if "stok_tribun" not in st.session_state:
    st.session_state.stok_tribun = {
        match["match_id"]: distribusi_stok(1000) for match in jadwal_pertandingan
    }

if "riwayat" not in st.session_state:
    st.session_state.riwayat = []

harga_tribun = {
    "VIP": 500_000,
    "Barat": 300_000,
    "Timur": 250_000,
    "Utara / Selatan": 150_000
}

def simpan_booking_ke_service(match_id, nama_pembeli, jumlah_tiket, tribun):
    payload = {
        "event_id": match_id,
        "nama_pemesan": nama_pembeli,
        "jumlah_tiket": jumlah_tiket,
        "tribun": tribun  # Tambahkan field tribun di sini!
    }
    try:
        res = requests.post("http://localhost:8002/bookings", json=payload)
        res.raise_for_status()
        return res.json()
    except Exception as e:
        st.warning(f"Gagal menyimpan ke Booking Service: {e}")
        return None

st.title("🎟️ Pemesanan Tiket Pertandingan")

for idx, match in enumerate(jadwal_pertandingan):
    match_id = match["match_id"]
    stok_tribun = st.session_state.stok_tribun[match_id]
    penjualan_tribun = st.session_state.penjualan[match_id]
    sisa_tribun = {k: stok_tribun[k] - penjualan_tribun[k] for k in stok_tribun}

    # Tambahkan baris ini untuk mendefinisikan 'tersedia'
    tersedia = sum(sisa_tribun.values())

    tribun_options = [f"{k} ({sisa_tribun[k]} kursi)" for k in harga_tribun.keys()]
    tribun_map = {f"{k} ({sisa_tribun[k]} kursi)": k for k in harga_tribun.keys()}

    with st.expander(f"📌 {match['nama']} ({tersedia} tiket tersedia)" + (" — Derby hampir di degradasi di tahun 2025 😂😂😂" if match_id == "EVT001" else "")):
        st.markdown(f"📍 Lokasi: {match['lokasi']}  \n⏰ Jam: {match['jam']}  \n💸 Harga Dasar: Rp{match['harga']:,}")

        tribun_label = st.radio(
            "Pilih Tribun", tribun_options, key=f"tribun_{idx}"
        )
        tribun = tribun_map[tribun_label]
        jumlah = st.number_input(
            "Jumlah Tiket", min_value=1, max_value=sisa_tribun[tribun], value=1, key=f"jumlah_{idx}"
        )

        # Tambahkan input nama pembeli di sini
        nama_pembeli = st.text_input("Nama Pemesan", key=f"nama_{idx}")

        harga_dasar = match["harga"]
        harga_tiket = harga_dasar + harga_tribun[tribun]
        total_harga = jumlah * harga_tiket
        st.write(f"Total Harga: Rp{total_harga:,}")

        if st.button(f"Pesan Tiket - {match_id}", key=f"btn_{idx}"):
            if nama_pembeli.strip() == "":
                st.warning("Masukkan nama pembeli!")
            else:
                booking_response = simpan_booking_ke_service(match_id, nama_pembeli, jumlah, tribun)
                if booking_response:
                    st.session_state.penjualan[match_id][tribun] += jumlah
                    st.session_state.riwayat.append({
                        "Nama": nama_pembeli,
                        "Match": match["nama"],
                        "Tribun": tribun,
                        "Jumlah": jumlah,
                        "Total": total_harga
                    })
                    st.success(f"🎉 Tiket berhasil dipesan oleh {nama_pembeli}!")

                    payload = {
                        "booking_id": booking_response["booking_id"],
                        "total_harga": total_harga,
                        "status": "terbayar",
                        "nama_pemesan": nama_pembeli,     
                        "jumlah_tiket": jumlah            
                    }
                    try:
                        response = requests.post("http://localhost:8003/payments", json=payload)
                        response.raise_for_status()
                        qr_base64 = response.json()["qr_image_base64"]
                        qr_img_url = f"data:image/png;base64,{qr_base64}"

                        st.markdown(f"""
                        <div style="text-align: center;">
                            <img src="{qr_img_url}" width="200"><br>
                            <label style="color: green;">✅ Scan QR ini untuk membayar<br>(simulasi)</label><br><br>
                        </div>
                        """, unsafe_allow_html=True)

                        if st.button(f"Klik untuk konfirmasi pembayaran (demo) - {match_id}"):
                            try:
                                # Kirim request ke Payment Service untuk update status pembayaran
                                payment_id = response.json().get("payment_id")  # Pastikan payment_id tersedia di response
                                if payment_id:
                                    confirm_payload = {"status": "terbayar"}
                                    confirm_res = requests.patch(f"http://localhost:8003/payments/{payment_id}", json=confirm_payload)
                                    confirm_res.raise_for_status()
                                st.balloons()
                                st.success("🎉 Pembayaran berhasil disimpan! (simulasi)")
                                st.markdown("""
                                <div style="text-align: center;">
                                    <a href="http://localhost:8003/payments" target="_blank">
                                        🧒️ Lihat semua data pembayaran
                                    </a>
                                </div>
                                """, unsafe_allow_html=True)
                            except Exception as e:
                                st.warning(f"Gagal mengkonfirmasi pembayaran: {e}")

                    except Exception as e:
                        st.warning(f"Gagal memuat QR dari Payment Service: {e}")

st.header("📊 Statistik Penjualan")

if st.session_state.riwayat:
    st.header("📒 Riwayat Pemesanan (Lokal)")
    df_log = pd.DataFrame(st.session_state.riwayat)
    st.dataframe(df_log, use_container_width=True)

for match in jadwal_pertandingan:
    match_id = match["match_id"]
    total_terjual = sum(st.session_state.penjualan[match_id].values())
    st.write(f"### {match['nama']} — Total Terjual: {total_terjual} tiket")

    df_stat = pd.DataFrame({
        "Tribun": list(st.session_state.penjualan[match_id].keys()),
        "Jumlah Terjual": list(st.session_state.penjualan[match_id].values())
    })
    fig = px.pie(df_stat, names="Tribun", values="Jumlah Terjual", title="Distribusi Tiket Terjual")
    st.plotly_chart(fig, use_container_width=True, key=f"chart_{match_id}")
