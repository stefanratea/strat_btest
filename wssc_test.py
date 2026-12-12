import websocket
import threading
import pytz
import datetime as dt

def run_user_data_listener(url):
  def on_message_user(ws, message):
    print(message)

  def on_error_user(ws, error):
      print(dt.datetime.now(pytz.utc), " error_user ->" ,error)

  def on_close_user(ws, close_status_code, close_msg):
      print(dt.datetime.now(pytz.utc), " ### closed_user ###")

  def on_open_user(ws):
      print(dt.datetime.now(pytz.utc), " ### open_user ###")
      ws.send("AQA")
      websocket.enableTrace(False)

  def Connect():
      websocket.enableTrace(False)
      ws = websocket.WebSocketApp(url,
                                  on_open=on_open_user,
                                  on_message=on_message_user,
                                  on_error=on_error_user,
                                  on_close=on_close_user)
      ws.run_forever()

  Connect()

threading.Thread(target=run_user_data_listener, kwargs={'url': "ws://localhost:8888"}).start()