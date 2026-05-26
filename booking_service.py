import requests
import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List

app = FastAPI(title="Booking Service")
EVENT_SERVICE_URL = "http://127.0.0.1:8001"

TRIBUN_PRICES = {
    "VIP": 500_000,
    "Barat": 300_000,
    "Timur": 250_000,
    "Utara / Selatan": 150_000
}

class BookingPayload(BaseModel):
    event_id: str
    nama_pemesan: str = Field(..., min_length=2)
    jumlah_tiket: int = Field(..., gt=0)
    tribun: str  # Tambahkan field tribun

class BookingResponse(BaseModel):
    booking_id: str
    event_id: str
    nama_event: str
    nama_pemesan: str
    jumlah_tiket: int
    tribun: str  # Tambahkan field tribun
    total_harga: float
    status: str

bookings_db: List[BookingResponse] = []

@app.post("/bookings", status_code=201, response_model=BookingResponse)
async def create_booking(booking_payload: BookingPayload):
    try:
        response = requests.get(f"{EVENT_SERVICE_URL}/events/{booking_payload.event_id}")
        response.raise_for_status()
        event_data = response.json()
    except requests.exceptions.RequestException:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan")

    if event_data['stok'] < booking_payload.jumlah_tiket:
        raise HTTPException(status_code=400, detail="Stok tidak cukup")

    try:
        requests.post(f"{EVENT_SERVICE_URL}/events/{booking_payload.event_id}/reduce_stock", params={"quantity": booking_payload.jumlah_tiket})
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Gagal kurangi stok: {e}")

    # Hitung total harga berdasarkan penjumlahan harga dasar dan harga tribun
    harga_tribun = TRIBUN_PRICES.get(booking_payload.tribun, 0)
    harga_dasar = event_data['harga']
    total_harga = (harga_dasar + harga_tribun) * booking_payload.jumlah_tiket

    new_booking = BookingResponse(
        booking_id=f"BOOK-{uuid.uuid4().hex[:6].upper()}",
        event_id=booking_payload.event_id,
        nama_event=event_data['nama'],
        nama_pemesan=booking_payload.nama_pemesan,
        jumlah_tiket=booking_payload.jumlah_tiket,
        tribun=booking_payload.tribun,  # Simpan field tribun
        total_harga=total_harga,
        status="CONFIRMED"
    )
    bookings_db.append(new_booking)
    return new_booking

@app.get("/bookings", response_model=List[BookingResponse])
async def get_bookings():
    return bookings_db

@app.delete("/bookings/{booking_id}")
async def delete_booking(booking_id: str):
    booking = next((b for b in bookings_db if b.booking_id == booking_id), None)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking tidak ditemukan")
    try:
        requests.post(f"{EVENT_SERVICE_URL}/events/{booking.event_id}/increase_stock", params={"quantity": booking.jumlah_tiket})
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Gagal kembalikan stok: {e}")
    bookings_db.remove(booking)
    return {"message": "Booking dihapus dan stok dikembalikan."}