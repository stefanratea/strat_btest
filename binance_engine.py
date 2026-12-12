
import json
# import os
import sys
import datetime
import math
import pandas as pd
import numpy
import queue
import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter
import matplotlib.dates as mdates
from IPython.display import HTML, display
from collections import deque
# import requests
import websocket
import threading
import datetime as dt
import pytz
from datetime import datetime, timedelta
from urllib.request import urlopen
# from requests.auth import HTTPBasicAuth
# from zipfile import ZipFile
import asyncio
import websockets
import uuid

#from werkzeug.datastructures import ImmutableMultiDict
from flask import Flask, request

from requestMan_1 import RequestManager
from ProcessFunctions import *
from Plotting import *
from UtilityFunctions import *

numpy_ver = numpy.__version__
print(sys.version_info)
numpy.set_printoptions(suppress = True, precision=4)

wss_server_host = 'localhost'
wss_server_port = 8888
flask_port = 8884

app = Flask(__name__)
@app.route('/TRADE', methods=['POST'])
def result_trade():
    dict = request.form.to_dict(flat=False)
    response = process_trade(dict)
    return response
    # return json.dumps({
    #   "orderId": order_id,
    #   "symbol": dict['symbol'][0],
    #   "status": "NEW",
    #   "clientOrderId": dict['newClientOrderId'][0],
    #   "price": dict['price'][0],
    #   "avgPrice": "0.00",
    #   "origQty": dict['quantity'][0],
    #   "executedQty": "0.000",
    #   "cumQty": "0.000",
    #   "cumQuote": "0.00000",
    #   "timeInForce": dict['timeInForce'][0],
    #   "type": dict['type'][0],
    #   "reduceOnly": False,
    #   "closePosition": False,
    #   "side": dict['side'][0],
    #   "positionSide": dict['positionSide'][0],
    #   "stopPrice": "0.00",
    #   "workingType": "CONTRACT_PRICE",
    #   "priceProtect": False,
    #   "origType": dict['type'][0],
    #   "priceMatch": "NONE",
    #   "selfTradePreventionMode": "NONE",
    #   "goodTillDate": 0,
    #   "updateTime": 1705685101196
    # })

@app.route('/DELETE', methods=['POST'])
def result_delete():
    # print(request.form) # should display 'bar'
    delete_trade(request.form)
    return json.dumps({"message":'Received !'}) # response to your request.

position_id = 0
order_id = 0
# print(str(uuid.uuid4().int)[:10])

def process_trade(dict):
  global TRADERS, book_of_all_trades
  result = [x for x in TRADERS if x.id == dict['traderID'][0]]
  if result != []:
    sign_side = 1 if dict['side'][0] == "BUY" else -1
    sign_position_side = 1 if dict['positionSide'][0] == "LONG" else -1
    if sign_position_side * sign_side > 0: #OPEN POSITION
      can_afford, order_cost = result[0].can_afford(float(dict['quantity'][0]), float(dict['price'][0]))
      if can_afford:
        order_id = str(uuid.uuid4().int)[:10]
        send_order_trade_update(result[0], order_id, dict['symbol'][0],dict['newClientOrderId'][0],dict['side'][0],dict['type'][0],dict['timeInForce'][0],dict['quantity'][0],dict['price'][0],"NEW", "NEW", False, dict['positionSide'][0])
        dict['orderId'] = [order_id]
        result[0].open_orders.append(dict)
        # print(order_id)
        result[0].available_balance -= order_cost
        return json.dumps({
          "orderId": order_id,
          "symbol": dict['symbol'][0],
          "status": "NEW",
          "clientOrderId": dict['newClientOrderId'][0],
          "price": dict['price'][0],
          "avgPrice": "0.00",
          "origQty": dict['quantity'][0],
          "executedQty": "0.000",
          "cumQty": "0.000",
          "cumQuote": "0.00000",
          "timeInForce": dict['timeInForce'][0],
          "type": dict['type'][0],
          "reduceOnly": False,
          "closePosition": False,
          "side": dict['side'][0],
          "positionSide": dict['positionSide'][0],
          "stopPrice": "0.00",
          "workingType": "CONTRACT_PRICE",
          "priceProtect": False,
          "origType": dict['type'][0],
          "priceMatch": "NONE",
          "selfTradePreventionMode": "NONE",
          "goodTillDate": 0,
          "updateTime": 1705685101196
        })
      else:
        return json.dumps({
          "code": -2019,
          "msg": "Margin is insufficient."
        })
    else: #CLOSE POSITION
      order_id = str(uuid.uuid4().int)[:10]
      send_order_trade_update(result[0], order_id, dict['symbol'][0],dict['newClientOrderId'][0],dict['side'][0],dict['type'][0],dict['timeInForce'][0],dict['quantity'][0],dict['price'][0],"NEW", "NEW", False, dict['positionSide'][0])
      dict['orderId'] = [order_id]
      result[0].open_orders.append(dict)
      # print(order_id)
      return json.dumps({
        "orderId": order_id,
        "symbol": dict['symbol'][0],
        "status": "NEW",
        "clientOrderId": dict['newClientOrderId'][0],
        "price": dict['price'][0],
        "avgPrice": "0.00",
        "origQty": dict['quantity'][0],
        "executedQty": "0.000",
        "cumQty": "0.000",
        "cumQuote": "0.00000",
        "timeInForce": dict['timeInForce'][0],
        "type": dict['type'][0],
        "reduceOnly": False,
        "closePosition": False,
        "side": dict['side'][0],
        "positionSide": dict['positionSide'][0],
        "stopPrice": "0.00",
        "workingType": "CONTRACT_PRICE",
        "priceProtect": False,
        "origType": dict['type'][0],
        "priceMatch": "NONE",
        "selfTradePreventionMode": "NONE",
        "goodTillDate": 0,
        "updateTime": 1705685101196
      })

  else:
    book_of_all_trades.put("ORDER WITHOUT TRADER")
    # print("ORDER WITHOUT TRADER")

def delete_trade(trade):
  global TRADERS, book_of_all_trades
  dict = trade.to_dict(flat=False)
  result = [x for x in TRADERS if x.id == dict['traderID'][0]]
  symbol = dict['symbol'][0]
  order_ids = dict['orderIdList']
  # print(order_ids)
  # print(result[0].open_orders)
  if result != []:
    for id in order_ids:
      order_to_remove = [x for x in result[0].open_orders if x["orderId"][0] == id]
      if order_to_remove != []:
        # print(result[0].LVG)
        # print(float(order_to_remove['quantity'][0]))
        # print(float(order_to_remove['price'][0]))
        balance, liq_price = binance_btc_liq_leverage(result[0].LVG, float(order_to_remove[0]['quantity'][0]), float(order_to_remove[0]['price'][0]))
        result[0].available_balance += balance
        result[0].open_orders.remove(order_to_remove[0])
        book_of_all_trades.put("ORDER " + str(id) + " DELETED!")
      else:
        book_of_all_trades.put("ORDER TO BE REMOVED WAS NOT FOUND")
  else:
    book_of_all_trades.put("ORDER WITHOUT TRADER")

hh_mm = DateFormatter('%H:%M')
xlocator = mdates.MinuteLocator(interval = 240)
def update_plot(stock_prices, fig, axs):
  global TRADERS, period, latest_traded_price
  axs.clear()

  axs.grid(color=(1,1,1,0.2), linestyle='-', linewidth=1, zorder=0)
  xmin = -5
  xmax = period + 10
  # "up" dataframe will store the stock_prices  
  # when the closing stock price is greater 
  # than or equal to the opening stock prices 
  up = stock_prices[stock_prices.close >= stock_prices.open] 
    
  # "down" dataframe will store the stock_prices 
  # when the closing stock price is 
  # lesser than the opening stock prices 
  down = stock_prices[stock_prices.close < stock_prices.open] 
    
  #col1 = 'red'

  # When the stock prices have increased, then it
  # will be represented by green color candlestick
  # col2 = 'green'

  color_red = (0.949, 0.219, 0.352)
  color_green = (0.043, 0.549, 0.458)
  
  # Set the width of candlestick elements
  width = 0.8
  width2 = 0.1

  # Plot the up prices of the stock
  axs.bar(up.index, up.close-up.open, width, bottom=up.open, color=color_green)
  axs.bar(up.index, up.high-up.close, width2, bottom=up.close, color=color_green)
  axs.bar(up.index, up.low-up.open, width2, bottom=up.open, color=color_green)

  # Plot the down prices of the stock
  axs.bar(down.index, down.close-down.open, width, bottom=down.open, color=color_red)
  axs.bar(down.index, down.high-down.open, width2, bottom=down.open, color=color_red)
  axs.bar(down.index, down.low-down.close, width2, bottom=down.close, color=color_red)

  no_orders = []
  index = 0
  for trader in TRADERS:
    for order in trader.open_orders:
      no_orders.append(float(order['price'][0]))
      color = color_red if order['side'][0] == "SELL" else color_green
      axs.axhline(y = float(order['price'][0]), color = color, linestyle = (0, (1, 4)), linewidth=2)
      bubble_text = str(trader.id) + "\n" + order['positionSide'][0] + "\n" + str(order['quantity'][0]) + "\n" + order['side'][0] + "\n" + order['price'][0]
      axs.annotate(bubble_text, weight='bold', color=(1,1,1,0.6),
            xy=(xmin + index, float(order['price'][0])), xycoords='data',
            xytext=(0, 0), textcoords='offset points',
            size=5, va="center",
            bbox=dict(boxstyle="round", fc=trader.color, ec="black"))
      
    for pos in trader.open_positions:
      no_orders.append(pos.entry)
      color = color_red if pos.position_side == "SHORT" else color_green
      axs.axhline(y = pos.entry, color = color, linestyle = '-.', linewidth=2)
      bubble_text = str(trader.id) + "\n" + str(pos.position_side) + "\n" + str(round(pos.amount_btc, 3)) + "\n"  +  str(pos.entry) + "\n" + str(round(pos.current_PNL(latest_traded_price),2)) + "$"
      axs.annotate(bubble_text, weight='bold', color=(1,1,1,0.6),
            xy=(xmax - index, pos.entry), xycoords='data',
            xytext=(0, 0), textcoords='offset points',
            size=5, va="center",
            bbox=dict(boxstyle="round", fc=trader.color, ec="black"))
    index += 3
  # axs.xaxis.set_major_formatter(hh_mm)
  # axs.set_xlim(xmin=stock_prices.index[0], xmax=stock_prices.index[len(stock_prices)-1])
  if no_orders != []:
    ymin = stock_prices['low'].min() if stock_prices['low'].min() < numpy.array(no_orders).min() else numpy.array(no_orders).min()
    ymax = stock_prices['high'].max() if stock_prices['high'].max() > numpy.array(no_orders).max() else numpy.array(no_orders).max()
  else:
    ymin = stock_prices['low'].min()
    ymax = stock_prices['high'].max()

  axs.set_ylim(ymin=ymin - 75, ymax=ymax + 75)
  axs.set_xlim(xmin=xmin, xmax=xmax)
  # rotating the x-axis tick labels at 30degree  
  # towards right 
  # plt.xticks(rotation=30, ha='right') 

  fig.canvas.draw()
  fig.canvas.flush_events()

#@title Fee structure
Fee_Maker = 0.02 / 100
Fee_Taker = 0.05 / 100

requestMan = RequestManager('key', 'scrt')

df = pd.DataFrame({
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
chart_update_time = 3 #seconds

last_avg_price = 0
is_first_minute = True
latest_traded_price = 0

last_min_H = 0
last_min_L = 0
last_min_O = 0
last_min_C = 0

LVG = 125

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
        true_avg_price, o, h, c, l = process_minute(current_minute_data)
        current_period_data.append(numpy.array([pd.to_datetime(current_minute), float(o), float(h), float(l), float(c), float(true_avg_price)]))
        index_minute += 1
        i += 1
def process_minute(frame):
    global last_min_H, last_min_L, last_min_O, last_min_C
    O = frame.loc[1]['price']
    C = frame.loc[len(frame)-1]['price']
    H = frame.max(numeric_only=True)['price']
    L = frame.min(numeric_only=True)['price']
    # print("O:",last_min_O, "C:",last_min_C, "H:",last_min_H, "L:",last_min_L)
    return (numpy.sum(frame['price']) / len(frame)), O, H, C ,L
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

class Trader:
  def __init__(self, id, color, starting_balance, websocket):
    global LVG
    self.id = id
    self.color = color
    self.websocket = websocket
    self.LVG = LVG
    self.starting_balance = starting_balance
    self.current_balance = starting_balance
    self.available_balance = starting_balance
    self.open_orders = []
    self.open_positions = []

  def can_afford(self, amount_btc, entry_price):
    balance, liq_price = binance_btc_liq_leverage(self.LVG, amount_btc, entry_price)
    if self.current_balance >= balance:
      return True, balance
    else:
      return False, balance
    
  def execute_order(self, order, execution_price, transaction_time, maker):
    global position_id, Fee_Maker, Fee_Taker, book_of_all_trades
    result = [x for x in self.open_positions if x.symbol == order['symbol'][0] and x.position_side == order['positionSide'][0]]
    # print(result)

    send_order_trade_update(self, order['orderId'][0], order['symbol'][0],order['newClientOrderId'][0],order['side'][0],order['type'][0],order['timeInForce'][0],order['quantity'][0],execution_price,"TRADE", "FILLED", False,order['positionSide'][0])
    if result == []:
        if (order['side'][0] == "SELL" and order['positionSide'][0] == "SHORT") or (order['side'][0] == "BUY" and order['positionSide'][0] == "LONG"):
          pos = Position(position_id, order['symbol'][0], order['side'][0], order['positionSide'][0], execution_price, float(order['quantity'][0]), transaction_time, maker)
          self.open_position(pos)
          position_id += 1
          self.current_balance -= pos.balance
          self.current_balance -= pos.fee
          book_of_all_trades.put(self.id + " " + str(round(self.current_balance,3)) + " id:" + str(pos.id) + " q:" + str(pos.amount_btc) +
                                " fee:" + str(round(pos.fee,3)) + " " + str(order['orderId'][0]) + " " + str(order['newClientOrderId'][0]) + " executed! at " + str(execution_price))
          # print(order['newClientOrderId'][0], " executed! at ", execution_price)
          # print("\n\n\n")
        self.open_orders.remove(order)
    else:
        if (order['side'][0] == "SELL" and order['positionSide'][0] == "SHORT") or (order['side'][0] == "BUY" and order['positionSide'][0] == "LONG"):
          position_id += 1
          self.open_positions.remove(result[0])
          new_pos = Position(position_id, order['symbol'][0], order['side'][0], order['positionSide'][0], execution_price, float(order['quantity'][0]), transaction_time, maker)
          total_position = result[0].merge_position(new_pos)
          self.open_position(total_position)
          self.current_balance -= new_pos.balance
          self.current_balance -= new_pos.fee
          self.open_orders.remove(order)
          book_of_all_trades.put(self.id + " " + str(round(self.current_balance,3)) + " MERGE id:" + str(total_position.id) + " q:" + str(total_position.amount_btc) +
                                " fee:" + str(round(new_pos.fee,3)) + " " + str(order['orderId'][0]) + " " + str(order['newClientOrderId'][0]) + " executed! at " + str(execution_price))
          # print(order['newClientOrderId'][0], " executed! at ", execution_price)
          # print("\n\n\n")
        else:
          position_id += 1
          closed_PNL, free_balance = result[0].close_position(execution_price, float(order['quantity'][0]))
          fee = Fee_Maker if maker else Fee_Taker
          closed_fee = fee * execution_price * float(order['quantity'][0])
          self.current_balance += free_balance + closed_PNL
          self.current_balance -= closed_fee
          self.open_orders.remove(order)
          book_of_all_trades.put(self.id + " " + str(round(self.current_balance,3)) + " CLOSED Fee:" + str(round(closed_fee,4)) + 
                                " id" + str(result[0].id) + " q:" + str(order['quantity'][0]) + " " + str(order['orderId'][0]) + " " +  str(order['newClientOrderId'][0]) + " executed! at " + str(execution_price))
          # print(" Fee:", round(closed_fee,4), "\n", order['newClientOrderId'][0], " executed! at ", execution_price)
          # print("\n\n\n")
          if math.isclose(result[0].amount_btc, 0):
            self.open_positions.remove(result[0])
    send_account_update(self)
  def open_position(self, position):
    self.open_positions.append(position)

  def liquidate_position(self, liquidation_price, position, time):
    global book_of_all_trades
    book_of_all_trades.put(str(self.id) + " " + position.position_side + " " + str(liquidation_price) + " LIQUIDATED! " + " ID:" + str(position.id) + " Ep:" + str(position.entry) + " pa:" + str(position.amount_usd) + " LOST:" + str(position.balance))
    # print(str(time) + " " + position.position_side + " " + str(liquidation_price) + " LIQUIDATED! " + " ID:" + str(position.id) + " Ep:" + str(position.entry) + " pa:" + str(position.amount_usd) + " LOST:" + str(position.balance))
    # print("\n\n\n")
    send_order_trade_update(self, position.id, position.symbol , "autoclose-XXX", position.side, "LIQUIDATION",
                            "GTC", position.amount_btc, liquidation_price, "CALCULATED", "NEW", False,
                            position.position_side)
    self.open_positions.remove(position)
    send_account_update(self)

class Position:
  def __init__(self, id, symbol, side, positionSide, entry, amount_btc, time, maker):
    global LVG
    self.id = id
    self.symbol = symbol
    self.side = side
    self.position_side = positionSide
    self.entry = entry
    self.amount_btc = amount_btc
    self.amount_usd = amount_btc * entry
    if maker == True:
      self.fee = Fee_Maker * self.amount_usd
    else:
      self.fee = Fee_Taker * self.amount_usd
    self.trade_time = time
    self.balance, self.liq_price = binance_btc_liq_leverage(LVG, amount_btc if self.position_side == "LONG" else -1 * amount_btc, entry)
    print(" Liq price:", self.liq_price, " Fee:", self.fee)

  def current_PNL(self, current_price):
     current_amount_usd = self.amount_btc * current_price
     sign = -1 if self.position_side == "SHORT" else 1
     return (current_amount_usd - self.amount_usd) * sign
  
  def merge_position(self, new_position):
    global LVG
    self.amount_btc += new_position.amount_btc
    self.amount_usd += new_position.amount_usd # if new_position.OPEN == True else new_position.amount_usd * -1
    self.entry = round(self.amount_usd/self.amount_btc,1)
    self.fee += new_position.fee
    self.trade_time = new_position.trade_time
    self.balance, self.liq_price = binance_btc_liq_leverage(LVG, self.amount_btc if self.position_side == "LONG" else -1 * self.amount_btc, self.entry)
    print("MERGIN NEW ORDER!")
    print(" Liq price:", self.liq_price)
    self.amount_btc = round(self.amount_btc,3)
    return self # new_position, closed_profit
  
  def close_position(self, price, amount_btc):
    global LVG, book_of_all_trades
    if amount_btc > self.amount_btc:
      book_of_all_trades.put(self.id + " TRIED TO CLOSE " + str(amount_btc) + " BUT ACCOUNT ONLY HAD " + str(self.amount_btc))
      amount_btc = self.amount_btc
    current_PNL = self.current_PNL(price)
    closed_PNL = current_PNL * amount_btc / self.amount_btc
    if math.isclose(amount_btc, self.amount_btc):
      self.amount_btc = 0
    else:
      self.amount_btc -= amount_btc
    self.amount_btc = round(self.amount_btc,3)
    self.amount_usd -= amount_btc * self.entry
    free_balance, liq = binance_btc_liq_leverage(LVG, amount_btc, price)
    self.balance -= free_balance
    print(self.id + self.position_side + " Closed " + str(amount_btc) + " PNL:" + str(round(closed_PNL,3)), end='')
    book_of_all_trades.put(self.position_side + " Closed " + str(amount_btc) + " PNL:" + str(round(closed_PNL,3)))
    return closed_PNL, free_balance

UP = "\x1B[1A"
CLR = "\x1B[0K"
def update_UP(count):
  global UP
  UP = "\x1B[" + str(1 + count * 2) + "A"

is_START_CANDLE = True
display_timer = datetime.now(pytz.utc)
def run_market(url):
  def on_message(ws, message):
      global TRADERS, UP, CLR, display_timer, is_START_CANDLE, df, df_fetch, position_id, start_minute, index_minute, current_period_data, last_avg_price, open_orders, open_positions, latest_traded_price, is_first_minute #, fig, axs
      raw_data = json.loads(message)
      transaction_time = pd.to_datetime(raw_data['T'], unit='ms', utc=True)
      latest_traded_price = float(raw_data['p'])
      string_display = ""
      for trader in TRADERS:
        string_long = "TRADER:" + trader.id + " CW:" + str(round(trader.current_balance,2)) + "$ "
        string_short= "TRADER:" + trader.id + " CW:" + str(round(trader.current_balance,2)) + "$ "
        for order in trader.open_orders:
         #if "ENTRY" in order['newClientOrderId'][0]:
            if order['side'][0] == "BUY" and latest_traded_price <= float(order['price'][0]):
              trader.execute_order(order, latest_traded_price, transaction_time, True)

            if order['side'][0] == "SELL" and latest_traded_price >= float(order['price'][0]):
              trader.execute_order(order, latest_traded_price, transaction_time, True)
        
        postitions_account_pnl = 0
        for position in trader.open_positions:
          postitions_account_pnl += position.balance + position.current_PNL(latest_traded_price)
          if position.position_side == "LONG":
            if position.liq_price >= latest_traded_price:
              trader.liquidate_position(latest_traded_price, position, datetime.now(pytz.utc))
            else:
              string_long += "ID:" + str(position.id) + " " + position.position_side + " Ep:" + str(position.entry) + " pa:" + str(round(position.amount_usd,3)) + "/" + str(round(position.amount_btc,5)) + " " + str(round(position.current_PNL(latest_traded_price),4)) + "$"
          else:
            if position.liq_price <= latest_traded_price:
              trader.liquidate_position(latest_traded_price, position, datetime.now(pytz.utc))
            else:
              string_short+= "ID:" + str(position.id) + " " + position.position_side + " Ep:" + str(position.entry) + " pa:" + str(round(position.amount_usd,3)) + "/" + str(round(position.amount_btc,5)) + " " + str(round(position.current_PNL(latest_traded_price),4)) + "$"
        
        index = string_long.find('ID')
        string_long = string_long[:index] + "T:" + str(round(trader.current_balance + postitions_account_pnl,2)) + "$ " + string_long[index:]

        index = string_short.find('ID')
        string_short = string_short[:index] + "T:" + str(round(trader.current_balance + postitions_account_pnl,2)) + "$ " + string_short[index:]

        string_display += f"{CLR}\n_>: {string_long} {CLR}\n_>: {string_short}"
      #print(str(transaction_time) + " " + str(latest_traded_price) + "\n" + positions_sting, end="\r", flush=True)
      string_time_trade = str(transaction_time) + " " + str(latest_traded_price)
      #print(f"{UP}->: {string_time_trade} {CLR}\n_>: {string_long} {CLR}\n_>: {string_short}")
      print(f"{UP}->: {string_time_trade}{string_display}")

      if bool_fetch_trade_history == True:
        if(raw_data['a'] > df_fetch.loc[len(df_fetch)-1, 'a'] and transaction_time < start_minute):
          aux_frame = pd.DataFrame([{'a':raw_data['a'], 'p':float(raw_data['p']), 'q':raw_data['q'], 'T':transaction_time, 'm':raw_data['m']}])
          # print(aux_frame.tail(1))
          df_fetch = pd.concat([df_fetch, aux_frame], ignore_index=True)
          # print(df_fetch.tail(1))

      if(transaction_time > start_minute and transaction_time <= (start_minute + timedelta(seconds=seconds))):
        if bool_fetch_trade_history == True:
          if is_first_minute == True:
            # is_first_minute = False
            df_fetch = df_fetch.rename(columns={"p": "price"}, errors="raise")
            aux_last_tradez = df_fetch.loc[len(df_fetch)-1:]
            print("AUXZ _ LAST TRADE = ", aux_last_tradez)
            display(df)
            df = df.drop(df.index[0:])
            df = pd.concat([aux_last_tradez, df.loc[:]]).reset_index(drop=True)
            process_period(df_fetch)
        df.loc[len(df.index)]= [raw_data['a'], float(raw_data['p']), raw_data['q'], transaction_time, raw_data['m']]
        # print(display_timer, datetime.now(pytz.utc))
        if display_timer <= datetime.now(pytz.utc):
          display_timer = datetime.now(pytz.utc) + timedelta(seconds=chart_update_time)
          if is_first_minute == True:
            is_first_minute = False
          else:
            true_avg_price,o,h,c,l = process_minute(df)
            if is_START_CANDLE == False:
              current_period_data.pop()
            current_period_data.append(numpy.array([pd.to_datetime(start_minute + timedelta(seconds=seconds)), float(o), float(h), float(l), float(c), float(true_avg_price)]))
            ohcldata = pd.DataFrame()
            for x in current_period_data:
                aux = pd.DataFrame(x.reshape(1,6), columns=['date','open','high','low','close','true_avg'])
                ohcldata = pd.concat([ohcldata, aux], ignore_index=True)
            # ohcldata.index = pd.DatetimeIndex(ohcldata['date'])
            # ohcldata = ohcldata.set_index('date')
            q.put(ohcldata)
            is_START_CANDLE = False

      if(transaction_time > start_minute + timedelta(seconds=seconds)):
        #print("\n" , index_minute , " minute ", "start ", start_minute, " end ", datetime.now(pytz.utc))
        if len(df) > 8:
          true_avg_price, o,h,c,l = process_minute(df)
          current_period_data.append(numpy.array([pd.to_datetime(start_minute + timedelta(seconds=seconds)), float(o), float(h), float(l), float(c), float(true_avg_price)]))
          # display(current_period_data)

          ohcldata = pd.DataFrame()
          for x in current_period_data:
              aux = pd.DataFrame(x.reshape(1,6), columns=['date','open','high','low','close','true_avg'])
              ohcldata = pd.concat([ohcldata, aux], ignore_index=True)
          # ohcldata.index = pd.DatetimeIndex(ohcldata['date'])
          # ohcldata = ohcldata.set_index('date')
          # ohcldata['Open'] = ohcldata['Open'].astype('float')
          # ohcldata['High'] = ohcldata['High'].astype('float')
          # ohcldata['Low'] = ohcldata['Low'].astype('float')
          # ohcldata['Close'] = ohcldata['Close'].astype('float')
          # ohcldata['Volume'] = ohcldata['Volume'].astype('float')
          # display(ohcldata)
          q.put(ohcldata)
           
        else:
          print("SHIIIIITTT what is going on?")

        start_minute += timedelta(seconds=seconds)
        index_minute += 1
        aux_last_trade = df.loc[len(df)-1:]
        df = df.drop(df.index[0:])
        df = pd.concat([aux_last_trade, df.loc[:]]).reset_index(drop=True)
        df.loc[len(df.index)]= [raw_data['a'], float(raw_data['p']), raw_data['q'], transaction_time, raw_data['m']]

  def on_error(ws, error):
      print("error ->" ,error)
      global start_minute, df_fetch
      print("\n\n\n") 
      #save_local_data_csv(df_fetch, "fetched_data/fetched_" + str(start_minute) + " - FULL DATA")

  def on_close(ws, close_status_code, close_msg):
      print("### closed ###", close_status_code, " ", close_msg)
      print("\n\n\n") 

  def on_open(ws):
      global start_time, start_minute
      print("Opened connection at ", start_time)
      print("\n\n\n")
      start_minute = start_time - timedelta(seconds=start_time.second, microseconds=start_time.microsecond) + timedelta(minutes=1) + timedelta(seconds=offset)
      if bool_fetch_trade_history == True:
          fetch_previous_trades()


  def Connect():
      websocket.enableTrace(False)
      ws = websocket.WebSocketApp(url,
                                    on_open=on_open,
                                    on_message=on_message,
                                    on_error=on_error,
                                    on_close=on_close)
      ws.run_forever(ping_interval=120, ping_timeout=20)

  Connect()
ws_market_thread = threading.Thread(target=run_market, kwargs={'url': "wss://fstream.binance.com/ws/btcusdt@aggTrade"})

period = 45
current_period_data = deque(maxlen=period)

q = queue.Queue()
fig, axs = plt.subplots(figsize =(10, 8))

fig.patch.set_facecolor((0.043, 0.054, 0.117))
axs.set_facecolor((0.094, 0.101, 0.149))
axs.tick_params(axis='x', colors='white')
axs.tick_params(axis='y', colors='white')
plt.rcParams.update({"ytick.color" : "w",
          "xtick.color" : "w",
          "axes.labelcolor" : "w",
          "axes.edgecolor" : "w",
          "axes.facecolor" : "w",
          "axes.titlecolor" : "w",
          })

colors = [(1,   0, 0.73, 0.6),
          (0.1, 0,   1,  0.6),
          (1,   0.4, 0,  0.6),
          (1,   0, 0.1,  0.6),
          (0.8, 1, 0,    0.6),]
TRADERS = set()

async def wss_hello(websocket):
  global TRADERS
  try:
    async for data in websocket:
      print(f"Trader: '{data}' joined!")
      print("\n\n\n")
      await websocket.send(json.dumps({"message": "Welcome trader " + data}))
      TRADERS.add(Trader(data, colors[len(TRADERS)], 10, websocket))
      update_UP(len(TRADERS))
  except websockets.ConnectionClosed:
    print(" WTFFFFF CLIENT DICTONNECTED \n\n\n")
    result = [x for x in TRADERS if x.websocket == websocket]
    TRADERS.remove(result[0])
    update_UP(len(TRADERS))

async def wss_send_message(trader, message):
  # for trader in TRADERS:
  #   await trader.websocket.send(message)
  try:
    await trader.websocket.send(message)
  except websockets.ConnectionClosed:
    print(" WTFFFFF CLIENT DICTONNECTED FROM WSS SEND MESSAGE \n\n\n\n")

def wss_server():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    ws_server = websockets.serve(wss_hello, wss_server_host, wss_server_port)

    loop.run_until_complete(ws_server)
    loop.run_forever() # this is missing
    loop.close()

wss_thread = threading.Thread(target=wss_server)
wss_thread.start()
ws_market_thread.start()

def send_order_trade_update(trader, order_id, symbol, client_order_id, side, order_type, TIF, quantity, price, exec_type, order_status, maker, position_side):
  message = {
    "e":"ORDER_TRADE_UPDATE",     # Event Type
    "E":1568879465651,            # Event Time
    "T":1568879465650,            # Transaction Time
    "o":{                             
      "s":symbol,                 # Symbol
      "c":client_order_id,        # Client Order Id
      "S":side,                   # Side
      "o":order_type,             # Order Type
      "f":TIF,                    # Time in Force
      "q":str(quantity),          # Original Quantity
      "p":str(price),             # Original Price
      "ap":"0",                   # Average Price
      "sp":"7103.04",             # Stop Price. Please ignore with TRAILING_STOP_MARKET order
      "x":exec_type,              # Execution Type
      "X":order_status,           # Order Status
      "i":order_id,                # Order Id
      "l":"0",                    # Order Last Filled Quantity
      "z":"0",                    # Order Filled Accumulated Quantity
      "L":"0",                    # Last Filled Price
      "N":"USDT",                 # Commission Asset, will not push if no commission
      "n":"0",                    # Commission, will not push if no commission
      "T":1568879465650,          # Order Trade Time
      "t":0,                      # Trade Id
      "b":"0",                    # Bids Notional
      "a":"0",                 # Ask Notional
      "m":maker,                  # Is this trade the maker side?
      "R":False,                  # Is this reduce only
      "wt":"CONTRACT_PRICE",      # Stop Price Working Type
      "ot":order_type,            # Original Order Type
      "ps":position_side,         # Position Side
      "cp":False,                 # If Close-All, pushed with conditional order
      "AP":"7476.89",             # Activation Price, only puhed with TRAILING_STOP_MARKET order
      "cr":"5.0",                 # Callback Rate, only puhed with TRAILING_STOP_MARKET order
      "pP": False,                # If price protection is turned on
      "si": 0,                    # ignore
      "ss": 0,                    # ignore
      "rp":"0",                   # Realized Profit of the trade
      "V":"EXPIRE_TAKER",         # STP mode
      "pm":"OPPONENT",            # Price match mode
      "gtd":0                     # TIF GTD order auto cancel time
    }
  }
  asyncio.run(wss_send_message(trader, json.dumps(message)))
def send_account_update(trader):
  message = {
    "e": "ACCOUNT_UPDATE",                # Event Type
    "E": 1564745798939,                   # Event Time
    "T": 1564745798938 ,                  # Transaction
    "a":                                  # Update Data
      {
        "m":"ORDER",                      # Event reason type
        "B":[                             # Balances
          {
            "a":"USDT",                   # Asset
            "wb":str(trader.current_balance),       # Wallet Balance
            "cw":str(trader.available_balance),         # Cross Wallet Balance
            "bc":"nein"            # Balance Change except PnL and Commission
          }
        ],
        "P":[
          # {
          #   "s":"BTCUSDT",            # Symbol
          #   "pa":"0",                 # Position Amount
          #   "ep":"0.00000",           # Entry Price
          #   "bep":"0",                # breakeven price
          #   "cr":"200",               # (Pre-fee) Accumulated Realized
          #   "up":"0",                 # Unrealized PnL
          #   "mt":"isolated",          # Margin Type
          #   "iw":"0.00000000",        # Isolated Wallet (if isolated position)
          #   "ps":"LONG"               # Position Side
          # },
          # {
          #   "s": "BTCUSDT",
          #   "pa": "-0.003",
          #   "ep": "42673.5",
          #   "cr": "-11.60620009",
          #   "up": "0.06210000",
          #   "mt": "isolated",
          #   "iw": "0.99855990",
          #   "ps": "SHORT",
          #   "ma": "USDT",
          #   "bep": "42664.9653"
          # }
        ]
      }
  }
  for position in trader.open_positions:
    message['a']['P'].append(
      {
        "s": position.symbol,
        "pa": str(round(position.amount_btc,3)),
        "ep": str(round(position.entry, 3)),
        "cr": "9",
        "up": "9",
        "mt": "isolated",
        "iw": "9",
        "ps": position.position_side,
        "ma": "USDT",
        "bep": "9"
      }
    )
  asyncio.run(wss_send_message(trader, json.dumps(message)))
def send_text(trader, text):
  asyncio.run(wss_send_message(trader, json.dumps(text)))

flask_thread = threading.Thread(target=lambda: app.run(debug=True, use_reloader=False, port=flask_port))
flask_thread.start()

plt.ion()
plt.show()

book_of_all_trades = queue.Queue()
f = open("exchange_log/book.txt", "w")
f.write("")
f.close()
def book_keep():
  if(book_of_all_trades.qsize() > 0):
    f = open("exchange_log/book.txt", "a")
    while(book_of_all_trades.qsize() > 0):
      f.write(str(datetime.now(pytz.utc)) + "> " + str(book_of_all_trades.get()) + "\n")
    f.close()

while(True):
  data = q.get()
  update_plot(data, fig, axs)
  book_keep()
print("HAHAHAHAHA")