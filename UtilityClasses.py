from UtilityFunctions import *

Fee_Maker = 0.02 / 100
Fee_Taker = 0.05 / 100

class Order:
    def __init__(self, order_id, order_name, position_side, side, price):
        self.order_id = order_id
        self.order_name = order_name
        self.position_side = position_side
        self.side = side
        self.price = price

# class Position:
#   def __init__(self, id, symbol, side, positionSide, entry, amount_btc, time, maker):
#     global LVG
#     self.id = id
#     self.symbol = symbol
#     self.side = side
#     self.position_side = positionSide
#     self.entry = entry
#     self.amount_btc = amount_btc
#     self.amount_usd = amount_btc * entry
#     if maker == True:
#       self.fee = Fee_Maker * self.amount_usd
#     else:
#       self.fee = Fee_Taker * self.amount_usd
#     self.trade_time = time
#     self.balance, self.liq_price = binance_btc_liq_leverage(LVG, amount_btc if self.position_side == "LONG" else -1 * amount_btc, entry)
#     print(" Liq price:", self.liq_price, " Fee:", self.fee)