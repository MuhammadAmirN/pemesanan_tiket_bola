import asyncio
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict

lock = asyncio.Lock()

class Event(BaseModel):
    nama: str = Field(..., min_length=3)
    stok: int = Field(..., ge=0)
    harga: float = Field(..., gt=0)

app = FastAPI(title="Event Service")

events_db: Dict[str, Event] = {
    "EVT001": Event(nama="🔥 Persis Solo vs Manchester United", stok=100, harga=75000),
    "EVT002": Event(nama="Persib Bandung vs Arema FC", stok=120, harga=60000),
    "EVT003": Event(nama="Bali United vs PSM Makassar", stok=80, harga=50000),
}

async def get_event_or_404(event_id: str) -> Event:
    event = events_db.get(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan")
    return event

@app.get("/events")
async def get_events():
    return events_db

@app.get("/events/{event_id}")
async def get_event_detail(event: Event = Depends(get_event_or_404)):
    return event

@app.post("/events/{event_id}/reduce_stock")
async def reduce_stock(quantity: int, event: Event = Depends(get_event_or_404)):
    if quantity < 1:
        raise HTTPException(status_code=400, detail="Jumlah tiket harus positif.")
    async with lock:
        if event.stok < quantity:
            raise HTTPException(status_code=400, detail=f"Stok tiket tidak mencukupi. Sisa: {event.stok}")
        event.stok -= quantity
    return event

@app.post("/events/{event_id}/increase_stock")
async def increase_stock(quantity: int, event: Event = Depends(get_event_or_404)):
    if quantity < 1:
        raise HTTPException(status_code=400, detail="Jumlah tiket harus positif.")
    async with lock:
        event.stok += quantity
    return print("✅ Event service aktif - endpoint siap")

