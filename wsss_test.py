import asyncio
import websockets
import threading
import pytz
from datetime import datetime, timedelta

CONNECTIONS = set()

async def hello(websocket):
    CONNECTIONS.add(websocket)
    async for data in websocket:
        print(f"Received: '{data}'")
        await websocket.send(data)

async def send_message(message):
    for websocket in CONNECTIONS:
        await websocket.send(message)

def wss_server():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    ws_server = websockets.serve(hello, 'localhost', 8888)

    loop.run_until_complete(ws_server)
    loop.run_forever() # this is missing
    loop.close()

threading.Thread(target=wss_server).start()


bot_pong_timer = datetime.now(pytz.utc) + timedelta(seconds=20)

while(True):
    print("hahha", end='\r')
    if datetime.now(pytz.utc) > bot_pong_timer:
        asyncio.run(send_message("This is some"))
        print(datetime.now(pytz.utc), " pong_timer:", bot_pong_timer)
        bot_pong_timer += timedelta(seconds=20)