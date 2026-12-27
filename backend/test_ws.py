import asyncio
import websockets
import json

async def test():
    uri = "ws://127.0.0.1:8000/ws?matchId=demo&since=0"

    async with websockets.connect(uri) as websocket:
        print("Connected to Krikbuzz Live!")

        while True:
            message = await websocket.recv()
            print(json.loads(message))

asyncio.run(test())