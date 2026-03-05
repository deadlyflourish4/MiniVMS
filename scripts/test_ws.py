import asyncio
import websockets

async def test():
    uri = "ws://localhost:8000/ws/camera-status"
    async with websockets.connect(uri) as ws:
        print("[OK] Connected to camera-status")

        # Gui ping
        await ws.send("ping")
        pong = await ws.recv()
        print(f"<- {pong}")  # "pong"

        # Doi broadcast
        print("Dang doi broadcast... (thu PATCH camera status o Swagger)")
        while True:
            msg = await ws.recv()
            print(f"[Broadcast]: {msg}")

asyncio.run(test())
