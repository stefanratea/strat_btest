import json
import os
import sys
import datetime
import math
import pandas as pd
import numpy
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from IPython.display import HTML, display
from collections import deque
import websocket
import threading
import datetime as dt
import pytz
from datetime import datetime, timedelta
from urllib.request import urlopen

from requestMan_1 import RequestManager
from strategy_basic import *
from UtilityFunctions import *
from ProcessFunctions import *
from Plotting import *

print(sys.version_info)
numpy.set_printoptions(suppress = True, precision=4)

old_f = sys.stdout
class F:
    nl = True
    def write(self, x):
        if x == '\n':
            old_f.write(x)
            self.nl = True
        elif self.nl:
            old_f.write('%s> %s' % (str(datetime.now(pytz.utc)), x))
            self.nl = False
        else:
            old_f.write(x)
    def flush(self):
        pass     
sys.stdout = F()

#@title some functions
def fetch_available_balance():
  global available_balance, starting_balance, leverage

  response = requestMan.send_signed_request("GET", "/fapi/v2/account")
  print(response)

  starting_balance = response['totalWalletBalance']
  available_balance = starting_balance

  for y in range(1, len(response['positions'])):
    if response['positions'][y]['symbol'] == 'BTCUSDT':
      print(json.dumps(response['positions'][y], indent=2))
      leverage = response['positions'][y]['leverage']

is_paper_trader = True
Fee_Maker = 0.02
Fee_Taker = 0.05

requestMan = RequestManager('key', 'scrt')

df = pd.DataFrame({
                   'a': pd.Series(dtype='int'),
                   'price': pd.Series(dtype='float'),
                   'q': pd.Series(dtype='str'),
                   'T': pd.Series(dtype='int'),
                   'm': pd.Series(dtype='bool')})
test = pd.DataFrame({
                   'a': pd.Series(dtype='int'),
                   'price': pd.Series(dtype='float'),
                   'q': pd.Series(dtype='str'),
                   'T': pd.Series(dtype='int'),
                   'm': pd.Series(dtype='bool')})
df_fetch = pd.DataFrame({
                   'a': pd.Series(dtype='int'),
                   'p': pd.Series(dtype='float'),
                   'q': pd.Series(dtype='str'),
                   'T': pd.Series(dtype='int'),
                   'm': pd.Series(dtype='bool')})

start_time = datetime.now(pytz.utc)
start_minute = datetime.now(pytz.utc)
index_minute = 0

bool_fetch_trade_history = True
seconds = 60 #unit window
offset = 0
period = 15
current_period_data = deque(maxlen=period)

last_avg_price = 0
predict_price = 0
is_first_minute = True
latest_traded_price = 0
last_min_H = 0
last_min_L = 0
last_min_O = 0
last_min_C = 0
LONG_current_position_amount = 0
SHORT_current_position_amount = 0

def process_period(frame):
    global period, current_period_data, index_minute
    i = 0
    print(frame.loc[0, 'T'])
    current_minute_start = frame.loc[0, 'T'] - timedelta(seconds=frame.loc[0, 'T'].second, microseconds=frame.loc[0, 'T'].microsecond) + timedelta(seconds=offset)
    print(current_minute_start)
    current_minute = current_minute_start
    while current_minute < current_minute_start + dt.timedelta(minutes=period):
      current_minute += dt.timedelta(minutes=1)
      current_minute_data = frame.loc[(frame['T'] <= current_minute) & (frame['T'] > current_minute - dt.timedelta(minutes=1))]
      if i >= 1:
        lozt_minute_data = frame.loc[(frame['T'] >= current_minute - dt.timedelta(minutes=2)) & (frame['T'] < current_minute - dt.timedelta(minutes=1))]
        aux_last_trade = lozt_minute_data.tail(1)
        #print(aux_last_trade)
        current_minute_data = pd.concat([aux_last_trade, current_minute_data.loc[:]]).reset_index(drop=True)

      if len(current_minute_data) > 8:
        print("\n" , index_minute , " minute ", "start ", current_minute - dt.timedelta(minutes=1), " end ", datetime.now(pytz.utc))
        current_minute_data = current_minute_data.reset_index(drop=True)
        #current_minute_data = current_minute_data.rename(columns={"p": "price"}, errors="raise")
        log_return, true_avg_price = process_minute(current_minute_data)
        current_period_data.append(numpy.insert(0, true_avg_price))
        index_minute += 1
        i += 1
def process_minute(frame):
    global last_min_H, last_min_L, last_min_O, last_min_C
    last_min_O = frame.loc[1]['price']
    last_min_C = frame.loc[len(frame)-1]['price']
    last_min_H = frame.max(numeric_only=True)['price']
    last_min_L = frame.min(numeric_only=True)['price']
    # print("O:",last_min_O, "C:",last_min_C, "H:",last_min_H, "L:",last_min_L)
    print("For this minute avg price is ", round(numpy.sum(frame['price']) / len(frame), 2),'trans count ', len(frame))
    return log_return(frame['price']) , (numpy.sum(frame['price']) / len(frame))
def fetch_previous_trades():
    global period, start_time, start_minute, current_period_data, df_fetch
    begin_data_minute = start_minute - timedelta(minutes=period)
    print("First fetched minute ", begin_data_minute)
    lastServerTrades, w = requestMan.send_public_request("/fapi/v1/aggTrades", {"symbol": "BTCUSDT", "startTime": int(begin_data_minute.timestamp()*1000), "limit": 1000})
    print("Current minute weight: ", w, " len ", len(lastServerTrades))

    df_temp = pd.DataFrame(lastServerTrades)
    df_temp['T'] = pd.to_datetime(df_temp['T'], unit='ms', utc=True)
    df_temp['p'] = df_temp['p'].astype(float)
    df_fetch = pd.concat([df_fetch,df_temp])

    while pd.to_datetime(lastServerTrades[len(lastServerTrades)-1]['T'], unit='ms', utc=True) < start_time:
      lastServerTrades, w = requestMan.send_public_request("/fapi/v1/aggTrades", {"symbol": "BTCUSDT", "fromId": lastServerTrades[len(lastServerTrades)-1]['a'] ,"limit":1000})
      print("Current minute weight: ", w, " len ", len(lastServerTrades), " time ", pd.to_datetime(lastServerTrades[len(lastServerTrades)-1]['T'], unit='ms', utc=True))

      df_temp = pd.DataFrame(lastServerTrades)
      df_temp['T'] = pd.to_datetime(df_temp['T'], unit='ms', utc=True)
      df_temp['p'] = df_temp['p'].astype(float)
      df_fetch = pd.concat([df_fetch,df_temp])

      if int(w) > 2200:
        break

    df_fetch = df_fetch.drop_duplicates(subset=['a', 'p', 'T'])
    df_fetch = df_fetch.drop(['f', 'l'], axis=1)
    print("Last fetched trade ID ", df_fetch.iloc[len(df_fetch)-1])
    df_fetch = df_fetch.reset_index(drop=True)
    # save_local_data_csv(df_fetch, "bot_trade_history/" + str(start_time) + "/fetched_data/fetched_" + str(start_minute) + " - " + str(begin_data_minute))

#@title Bot Management functions v2 (hedgemode)
tpsl_delta = 0
LONG_current_TP = 0
LONG_current_SL = 0
LONG_SL_orderId = 'default'
LONG_TP_orderId = 'default'
LONG_current_entry_price = 0
SHORT_current_TP = 0
SHORT_current_SL = 0
SHORT_SL_orderId = 'default'
SHORT_TP_orderId = 'default'
SHORT_current_entry_price = 0
current_order_ID = "default"

starting_balance = 10.000
available_balance = starting_balance

leverage = 10

looking_to_trade = 0
LONG_current_position_amount = 0
SHORT_current_position_amount = 0
SL_log_return = 0


active_orders = []
time_threshold_spam_orders = datetime.now(pytz.utc)

def process_account_update(ws, message):
	global STRATEGIES
	result = [x for x in STRATEGIES if x.websocket == ws]
	result[0].update_user_data(message)
    
def run_user_data_listener(name, strategy, url, settings=None):
	def on_message_user(ws, message):
		process_account_update(ws, message)

	def on_error_user(ws, error):
		print(dt.datetime.now(pytz.utc), " error_user ->" ,error)

	def on_close_user(ws, close_status_code, close_msg):
		print(dt.datetime.now(pytz.utc), " ### closed_user ###")

	def on_open_user(ws):
		global is_paper_trader
		print(dt.datetime.now(pytz.utc), " ### open_user ###")
		if is_paper_trader == True:
			ws.send(name)
		websocket.enableTrace(False)

	def Connect():
		global STRATEGIES
		websocket.enableTrace(False)
		ws = websocket.WebSocketApp(url,
									on_open=on_open_user,
									on_message=on_message_user,
									on_error=on_error_user,
									on_close=on_close_user)
		if settings != None:
			STRATEGIES.add(strategy(name, ws, requestMan, 10, settings))
		else:
			STRATEGIES.add(strategy(name, ws, requestMan, 10))
         
		ws.run_forever()
	Connect()
   
STRATEGIES = set()

user_data_url = ""
if is_paper_trader == True:
	user_data_url = "ws://localhost:8865"
else:
	response = requestMan.send_signed_request("POST", "/fapi/v1/listenKey")
	print("USER DATA LISTEN KEY ", response)
	listen_key = response['listenKey']
	user_data_url = "wss://fstream.binance.com/ws/" + listen_key

#thread_GTSB = threading.Thread(target=run_user_data_listener, kwargs={'name': 'GTS_B', 'strategy': StrategyBasic, 'url': user_data_url})
#thread_GTSB.start()
thread_GTS1 = threading.Thread(target=run_user_data_listener, kwargs={'name': 'GTS_5.01', 'strategy': StrategyGTS, 'url': user_data_url, 'settings': {'x_th': 5, 'y_th': 0.01, 'max_rank': 3, 'base_trade_amount': 0.003}})
thread_GTS2 = threading.Thread(target=run_user_data_listener, kwargs={'name': 'GTS_5.08', 'strategy': StrategyGTS, 'url': user_data_url, 'settings': {'x_th': 5, 'y_th': 0.08, 'max_rank': 3, 'base_trade_amount': 0.003}})
thread_GTS1.start()
thread_GTS2.start()
# thread_GTS2 = threading.Thread(target=run_user_data_listener, kwargs={'name': 'GTS_10.08', 'strategy': StrategyGTS, 'url': user_data_url, 'settings': {'x_th': 10, 'y_th': 0.08, 'max_rank': 3, 'base_trade_amount': 0.003}})
# thread_GTS1.start()

f = open("NOPUTS.txt", "w")
f.write("")
f.close()

bot_pong_timer = datetime.now(pytz.utc)

trade_thread_start = False
trade_on_time_thread = threading.Thread(target=None)
def trade_on_time(end_minute):
  global df, bot_pong_timer, start_minute, index_minute, current_period_data, last_avg_price, predict_price, TP_HIT, raw_data, latest_traded_price, x_th, y_th, max_allowed_position, last_order_time_LONG, last_order_time_SHORT, last_order_price_LONG, last_order_price_SHORT, LONG_current_position_amount, SHORT_current_position_amount
  while(True):
    if datetime.now(pytz.utc) >= end_minute:
      print("\n" , index_minute , " minute ", "start ", start_minute, " end ", datetime.now(pytz.utc))
      if len(df) > 8:
        log_return, true_avg_price = process_minute(df)
        current_period_data.append(numpy.insert(0, true_avg_price))
        # display(current_period_data)

        if index_minute > period-1:
          # DATA processing
          print("--- Done with data processing ---")
          
          predict_value = 1500 # to be implemented

          print("Predicted log return : ", predict_value)
          # manage_bot(round(last_avg_price,1), predict_value)

          predict_price = math.exp(predict_value/100) * current_avg_price
          
          for strategy in STRATEGIES:
            print("_______________________________________________________________________________________________________")
            print(', '.join("%s: %s" % item for item in vars(strategy).items()))
            strategy.update_minute_closed(predict_value,{   "Ck+1":predict_price,
                                                            "Ck": current_avg_price,
                                                            "Ck-1": last_avg_price,
                                                            "LRk+1": predict_value, 
                                                            "LRk": actual_LR,
                                                            "end_minute": end_minute})
            print("_______________________________________________________________________________________________________")
          last_avg_price = current_avg_price
          if last_predict_price == 0:
            last_predict_price = last_avg_price
          TP_HIT = False
      else:
        print("SHIIIIITTT what is going on?")

      start_minute += timedelta(seconds=seconds)
      index_minute += 1
      # save_local_data_csv(test, "bot_trade_history/" + str(start_time) + "/listened_data/BTCUSDT-TR-xx" + str(index_minute))
      aux_last_trade = df.loc[len(df)-1:]
      # print(df.head(5))
      # print(df.tail(5))
      df = df.drop(df.index[0:])
      df = pd.concat([aux_last_trade, df.loc[:]]).reset_index(drop=True)
      #df.loc[len(df.index)]= [raw_data['a'], float(raw_data['p']), raw_data['q'], pd.to_datetime(raw_data['T'], unit='ms', utc=True), raw_data['m']]
      # test.loc[len(test.index)]= [raw_data['a'], float(raw_data['p']), raw_data['q'], transaction_time, raw_data['m']]
      #print(df)
      if is_paper_trader == False:
        if datetime.now(pytz.utc) > bot_pong_timer:
          print(datetime.now(pytz.utc), " pong_timer:", bot_pong_timer)
          bot_pong_timer += timedelta(seconds=900)
          response = requestMan.send_signed_request("POST", "/fapi/v1/listenKey")
          if listen_key != response['listenKey']:
            print("##### -- LISTEN KEYS ARE DIFFERENT !!!")
            exit()
          f = open("NOPUTS.txt", "a")
          f.write("Sent PONG " + str(datetime.now(pytz.utc)) + str(response) + "\n")
          f.close()
      
      break
  return
TP_HIT = False

def run_market(url):
  def on_message(ws, message):
      global df, df_fetch, raw_data, trade_thread_start, trade_on_time_thread, bot_pong_timer, start_minute, index_minute, current_period_data, last_avg_price, predict_price, is_first_minute, latest_traded_price, TP_HIT #, fig, axs
      raw_data = json.loads(message)
      transaction_time = pd.to_datetime(raw_data['T'], unit='ms', utc=True)
      latest_traded_price = float(raw_data['p'])

      for strategy in STRATEGIES:
            strategy.update_price(latest_traded_price)
               
      if bool_fetch_trade_history == True:
        if(raw_data['a'] > df_fetch.loc[len(df_fetch)-1, 'a'] and transaction_time < start_minute):
          aux_frame = pd.DataFrame([{'a':raw_data['a'], 'p':float(raw_data['p']), 'q':raw_data['q'], 'T':transaction_time, 'm':raw_data['m']}])
          # print(aux_frame.tail(1))
          df_fetch = pd.concat([df_fetch, aux_frame], ignore_index=True)
          # print(df_fetch.tail(1))

      if(transaction_time > start_minute and transaction_time <= (start_minute + timedelta(seconds=seconds))):
        if bool_fetch_trade_history == True:
          if is_first_minute == True:
            is_first_minute = False
            # save_local_data_csv(df_fetch, "bot_trade_history/" + str(start_time) + "/fetched_data/fetched_" + str(start_minute) + " - FULL DATA")
            df_fetch = df_fetch.rename(columns={"p": "price"}, errors="raise")
            aux_last_tradez = df_fetch.loc[len(df_fetch)-1:]
            print("AUXZ _ LAST TRADE = ", aux_last_tradez)
            display(df)
            df = df.drop(df.index[0:])
            df = pd.concat([aux_last_tradez, df.loc[:]]).reset_index(drop=True)
            process_period(df_fetch)
        if round(predict_price, 0) == round(float(raw_data['p']),0) and TP_HIT == False:
           print("  -- TP PRICE HIT:", round(float(raw_data['p']),0))
           TP_HIT = True
        df.loc[len(df.index)]= [raw_data['a'], float(raw_data['p']), raw_data['q'], transaction_time, raw_data['m']]

        # print("thread_Alive: ", trade_on_time_thread.is_alive())

        if(transaction_time > (start_minute + timedelta(seconds=seconds - 10)) and transaction_time <= (start_minute + timedelta(seconds=seconds)) and trade_on_time_thread.is_alive() == False):
           trade_on_time_thread = threading.Thread(target=trade_on_time, kwargs={'end_minute': start_minute + timedelta(seconds=seconds)})
           trade_on_time_thread.start()

  def on_error(ws, error):
      print("error ->" ,error)
      global start_minute, df_fetch
      #save_local_data_csv(df_fetch, "fetched_data/fetched_" + str(start_minute) + " - FULL DATA")

  def on_close(ws, close_status_code, close_msg):
      print("### closed ###")

  def on_open(ws):
      global start_time, start_minute
      print("Opened connection at ", start_time)
      start_minute = start_time - timedelta(seconds=start_time.second, microseconds=start_time.microsecond) + timedelta(minutes=1) + timedelta(seconds=offset)
      print("Starting minute ", start_minute)
      # dir_maker(str(start_time), "bot_trade_history/")
      websocket.enableTrace(False)
      if bool_fetch_trade_history == True:
          fetch_previous_trades()

  def Connect():
      websocket.enableTrace(False)
      ws = websocket.WebSocketApp(url,
                                    on_open=on_open,
                                    on_message=on_message,
                                    on_error=on_error,
                                    on_close=on_close)
      ws.run_forever()

  Connect()
run_market("wss://fstream.binance.com/ws/btcusdt@aggTrade")
