import asyncio, json, random, datetime as dt
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from typing import Set
from contextlib import suppress

app = FastAPI()
clients: Set[WebSocket] = set()

def demo_msg():
    return {
        "ts": dt.datetime.utcnow().isoformat() + "Z",
        "device": "camera-1",
        "cow_id": random.choice(["RFID_123456","RFID_888888","RFID_999999"]),
        "fps": round(random.uniform(5.2, 9.5), 2),                 # ≥5
        "latency_ms": random.randint(120, 260),
        "iou": round(random.uniform(0.88, 0.96), 3),               # 目标≥0.9
        "hip_height_cm": round(random.uniform(120, 150), 1),
        "measurement_rate_hz": 5.0,                                # 目标≥5
        "id_confidence": round(random.uniform(0.985, 0.999), 3),   # 目标≥0.99
        "distance_m": 1.5,
        "point_resolution_cm": round(random.uniform(1.1, 1.5), 2)  # ≤1.5
    }

async def broadcast_loop():
    # 5Hz 推送，满足 DAT.1.0
    while True:
        await asyncio.sleep(0.2)
        msg = demo_msg()
        dead = []
        for c in list(clients):
            try:
                await c.send_text(json.dumps(msg))
            except Exception:
                dead.append(c)
        for d in dead:
            clients.discard(d)

@app.on_event("startup")
async def start():
    app.state.task = asyncio.create_task(broadcast_loop())

@app.on_event("shutdown")
async def stop():
    app.state.task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.task

@app.websocket("/ws")
async def ws(ws: WebSocket, device: str = Query(None), token: str = Query(None)):
    # 这里可以校验 token、按 device 分组（演示里不做复杂分组）
    await ws.accept()
    clients.add(ws)
    try:
        while True:
            # 可选接收前端指令（比如订阅某个 cow_id）
            await asyncio.sleep(60)
    except WebSocketDisconnect:
        clients.discard(ws)

