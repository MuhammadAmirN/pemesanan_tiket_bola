import qrcode
import uuid
import io
import base64
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict

app = FastAPI(title="Payment Service")

payments_db: Dict[str, Dict] = {}

class PaymentRequest(BaseModel):
    booking_id: str = Field(...)
    total_harga: float = Field(..., gt=0)
    status: str = Field(default="UNPAID")
    nama_pemesan: str = Field(..., min_length=2)  # Tambahkan ini
    jumlah_tiket: int = Field(..., gt=0)          # Tambahkan ini

class PaymentResponse(BaseModel):
    payment_id: str
    booking_id: str
    qr_image_base64: str
    status: str
    nama_pemesan: str           # Tambahkan ini
    jumlah_tiket: int           # Tambahkan ini

@app.get("/payments")
def list_all_payments():
    return payments_db

@app.post("/payments", response_model=PaymentResponse)
def generate_payment_qr(data: PaymentRequest):
    payment_id = f"PAY-{uuid.uuid4().hex[:6].upper()}"
    qr_data = f"PAYMENT_ID:{payment_id} | BOOKING_ID:{data.booking_id} | TOTAL:{data.total_harga}"
    qr_img = qrcode.make(qr_data)
    buffer = io.BytesIO()
    qr_img.save(buffer, format="PNG")
    img_base64 = base64.b64encode(buffer.getvalue()).decode()

    payments_db[payment_id] = {
        "booking_id": data.booking_id,
        "total": data.total_harga,
        "status": data.status,
        "nama_pemesan": data.nama_pemesan,    # Simpan nama
        "jumlah_tiket": data.jumlah_tiket     # Simpan jumlah tiket
    }

    return PaymentResponse(
        payment_id=payment_id,
        booking_id=data.booking_id,
        qr_image_base64=img_base64,
        status=data.status,
        nama_pemesan=data.nama_pemesan,       # Kembalikan nama
        jumlah_tiket=data.jumlah_tiket        # Kembalikan jumlah tiket
    )

@app.get("/payments/{payment_id}")
def get_payment_status(payment_id: str):
    payment = payments_db.get(payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Pembayaran tidak ditemukan")
    return payment