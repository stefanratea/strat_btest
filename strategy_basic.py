import numpy
import pandas as pd
import json
import math
import datetime as dt
import pytz
from UtilityClasses import *
from UtilityFunctions import *

class StrategyBasic:
    def __init__(self, name, ws, trader, starting_balance):
        self.name = name
        self.websocket = ws
        self.trader = trader
        self.is_paper_trader = False
        self.open_orders = []
        self.open_positions = []
        self.starting_balance = starting_balance
        self.current_balance = starting_balance
        self.available_balance = starting_balance
    
    def update_price(self, last_traded_price):
        self.last_traded_price = last_traded_price
    def update_minute_closed(self, prediction, data=None):
        self.prediction = prediction
        self.trade_post_only_market(-1,0.003,0)
    def update_user_data(self, raw_user_data):
        jline = json.loads(raw_user_data)
        jline['E'] = pd.to_datetime(jline['E'], unit='ms', utc=True)
        jline['T'] = pd.to_datetime(jline['T'], unit='ms', utc=True)
        match jline['e']:
            case "ORDER_TRADE_UPDATE":
                jline['o']['T'] = pd.to_datetime(jline['o']['T'], unit='ms', utc=True)
                if jline['o']['o'] == "LIQUIDATION":
                    self.on_liquidation(jline)
                else:
                    self.on_order_trade_update(jline)
                    result = [x for x in self.open_orders if x.order_id == jline['o']['i'] and x.order_name == jline['o']['c'] and jline['o']['X'] == "FILLED"]
                    if result != []:
                        self.on_order_trade_filled(jline)
                        self.open_orders.remove(result[0])
                        return
                        
                    result = [x for x in self.open_orders if x.order_id == jline['o']['i'] and x.order_name == jline['o']['c'] and jline['o']['X'] == "CANCELED"]
                    if result != []:
                        print("#@$%#^$&%$#@@%#^$&$$#@@#%^$ WHAT DAFQ HAPPENED HOW DID YOU CANCEL MY ORDER !!!! ")
                        return
                    result = [x for x in self.open_orders if x.order_id == jline['o']['i'] and x.order_name == jline['o']['c'] and jline['o']['X'] == "EXPIRED"]
                    if result != []:
                        print("#@$%#^$&%$#@@%#^$&$$#@@#%^$ WHAT DAFQ HAPPENED HOW DID YOU EXPIRE !!!!! ")
                    
            case "ACCOUNT_UPDATE":
                self.on_account_update(jline['a']['B'], jline['a']['P'])
                self.current_balance = float(jline['a']['B'][0]['wb'])
                self.available_balance = float(jline['a']['B'][0]['cw'])

                for position in jline['a']['P']:
                    result = [x for x in self.open_positions if x['s'] == position['s'] and x['ps'] == position['ps']]
                    if result != []: # update position
                        print("updated position")
                        self.open_positions.remove(result[0])
                        if math.isclose(float(position['pa']), 0):
                            print("POSITION WAS CLOSED")
                        else:
                            self.open_positions.append(position)
                    else:
                        print("opened new position")
                        self.open_positions.append(position)
                    print(position)
            case _:
                print("Case not matched ** check_account_update **", jline)
    
    def on_order_trade_update(self, order):
        print(order)
    def on_order_trade_filled(self, order):
        print("FILLED ", order)
    def on_account_update(self, balance, positions):
        print(balance, "\n", positions)
    def on_liquidation(self, order):
        print(order)

    def trade_post_only_market(self, side, amount, expected_log_return):
        order_name = "PO_MARKET_SHORT" if side < 0 else "PO_MARKET_LONG"
        reqparams = {
            "symbol": "BTCUSDT",
            "side": "SELL" if side < 0 else "BUY",
            "type": "LIMIT",
            "positionSide": "SHORT" if side < 0 else "LONG", # for hedge mode
            "quantity": str(amount),
            "price": str(self.last_traded_price),
            "newClientOrderId": order_name,
            "timeInForce": "GTX",
        }
        if self.is_paper_trader == True:
            reqparams['traderID'] = self.name
            response = self.trader.send_paper_request(reqparams)
        else:
            response = self.trader.send_signed_request("POST", "/fapi/v1/order", reqparams)
        # print(json.dumps(response, indent=2))
        if "symbol" in response:
            self.open_orders.append(Order(response['orderId'], response['clientOrderId'], response['positionSide'], response['side'], response['price']))
            print(self.name, "--> WAITING TO FILL ORDER ", response['orderId'], response['clientOrderId'])
            return response
        else:
            print(" ->OH BOY HERE WE GO SPAMMING AGAIN ", response)
            if response['code'] == -5022:
                time_end_spam = dt.datetime.now(pytz.utc) + dt.timedelta(seconds=25)
                starting_entry_price = self.last_traded_price
                offset_distance = 2
                not_placed = True
                while not_placed:
                    if time_end_spam < dt.datetime.now(pytz.utc):
                        print(" #- OUT OF TIME!")
                        not_placed = False
                        break
                    if abs(numpy.log((self.last_traded_price - side * offset_distance)/starting_entry_price) * 100) > abs(expected_log_return):
                        print(" #- DELTA DRIFT TOO BIG!", abs(numpy.log((self.last_traded_price - side * offset_distance)/starting_entry_price) * 100), " expected:", abs(expected_log_return))
                        not_placed = False
                        break
                    reqparams = {
                        "symbol": "BTCUSDT",
                        "side": "SELL" if side < 0 else "BUY",
                        "type": "LIMIT",
                        "positionSide": "SHORT" if side < 0 else "LONG", # for hedge mode
                        "quantity": str(amount),
                        "price": str(self.last_traded_price - side * offset_distance),
                        "newClientOrderId": order_name,
                        "timeInForce": "GTX",
                    }
                    response = self.trader.send_signed_request("POST", "/fapi/v1/order", reqparams)
                    print(response)
                    offset_distance += 2
                    if "code" in response:
                        if response['code'] != -5022:
                            not_placed = False
                            print(" #- SOME OTHER PROBLEM ARRISED!")
                            break
                    if "symbol" in response:
                        print(" #- ORDER PLACED!")
                        not_placed = False
                        self.open_orders.append(Order(response['orderId'], response['clientOrderId'], response['positionSide'], response['side'], response['price']))
                        print(self.name, "--> WAITING TO FILL ORDER ", response['orderId'], response['clientOrderId'])
                        return response
            return None
    def trade_limit(self, close, side, amount, price):
        oc_trade = -1 if close else 1
        order_name = "CLOSE_" if close else "ENTRY_"
        order_name += "LIMIT_SHORT" if side < 0 else "LIMIT_LONG"
        reqparams = {
            "symbol": "BTCUSDT",
            "side": "SELL" if side * oc_trade < 0 else "BUY",
            "positionSide": "LONG" if side * oc_trade < 0 else "SHORT",
            "type": "LIMIT",
            "quantity": str(amount),
            "price": str(price),
            "newClientOrderId": order_name, 
            # "workingType": "MARK_PRICE",
            "timeInForce": "GTX",
        }
        if self.is_paper_trader == True:
            reqparams['traderID'] = self.name
            response = self.trader.send_paper_request(reqparams)
        else:
            response = self.trader.send_signed_request("POST", "/fapi/v1/order", reqparams)

        if "symbol" in response:
            self.open_orders.append(Order(response['orderId'], response['clientOrderId'], response['positionSide'], response['side'], response['price']))
            print(self.name, "--> WAITING TO FILL ORDER ", response['orderId'], response['clientOrderId'])
            return response

class StrategyGTS(StrategyBasic):
    def __init__(self, name, ws, trader, starting_balance, settings=None):
        super().__init__(name, ws, trader, starting_balance)
        if settings != None:
            self.x_th = settings['x_th']
            self.y_th = settings['y_th']
            self.max_rank = settings['max_rank']
            self.base_trade_amount = settings['base_trade_amount']
        self.rank_LONG = 0
        self.rank_SHORT = 0
        self.last_order_time_LONG = dt.datetime.now(pytz.utc)
        self.last_order_time_SHORT = dt.datetime.now(pytz.utc)
        self.last_order_price_LONG = 100000
        self.last_order_price_SHORT = 1
        # print("CREATED STRATEGY WITH NAME ", self.name)
        self.is_paper_trader = True

    def update_minute_closed(self, prediction, data=None):
        predict_price = data["Ck+1"]
        current_avg_price = data["Ck"]
        last_avg_price = data["Ck-1"]
        predict_value = data["LRk+1"]
        actual_LR = data["LRk"]
        end_minute = data["end_minute"]
        
        if abs(predict_value) > 0.01:
            print("<____" + self.name + "____> Ck+1:", round(predict_price, 1), " Ck:", round(current_avg_price,1), " Ck-1:", round(last_avg_price,1), " LRk+1:", predict_value, " LRk", round(actual_LR,4))
            LR_D1 = predict_value - actual_LR
            print(" @@@ LR_D1:", LR_D1)
            D1 = predict_price - current_avg_price
            print(" @@@ D1 (Ck+1 - Ck):", round(D1,4))
            D2 = predict_price - 2 * current_avg_price + last_avg_price
            print(" @@@ D2 (Ck+1 - 2*Ck + Ck-1):", round(D2,4))

            if D1 > 1 and D2 > 0:
                print("       #### LONG TREND ####")
                if self.last_order_time_LONG < end_minute:
                    current_distance = numpy.log(self.last_traded_price/self.last_order_price_LONG) * 100
                    print("Time to BUY bby ", self.last_traded_price, " lnR LONG-1->latest_price ", current_distance)
                    if abs(current_distance) > self.y_th and current_distance < 0 and self.rank_LONG < 3: #abs(LONG_current_position_amount) <  max_allowed_position:
                        print(" $$$$$ MARKET BUY AT ", self.last_traded_price, " previous position ") #, self.LONG_current_position_amount)
                        response = self.trade_post_only_market(1, self.base_trade_amount * math.pow(2, self.rank_LONG), 0)
                        if response != None:
                            pass
                        self.rank_LONG += 1
                        self.last_order_time_LONG = end_minute + dt.timedelta(minutes=self.x_th)
                        self.last_order_price_LONG = self.last_traded_price

            if D1 < -1 and D2 < 0:
                print("       #### SHORT TREND ####")
                if self.last_order_time_SHORT < end_minute:
                    current_distance = numpy.log(self.last_traded_price/self.last_order_price_SHORT) * 100
                    print("Time to SELL bby ", self.last_traded_price, " lnR SHORT-1->latest_price ", current_distance)
                    if abs(current_distance) > self.y_th and current_distance > 0 and self.rank_SHORT < 3: #abs(SHORT_current_position_amount) <  max_allowed_position:
                            print(" $$$$$ MARKET SELL AT ", self.last_traded_price, " previous position ") #, SHORT_current_position_amount)
                            response = self.trade_post_only_market(-1, self.base_trade_amount * math.pow(2, self.rank_SHORT), 0)
                            if response != None:
                                pass
                            self.rank_SHORT += 1
                            self.last_order_time_SHORT = end_minute + dt.timedelta(minutes=self.x_th)
                            self.last_order_price_SHORT = self.last_traded_price
    
    def on_order_trade_update(self, order):
        pass
        # match order['o']['c']:
        #     case "ENTRY_ORDER_LONG":
        #         if order['o']['x'] == 'TRADE' and order['o']['X'] == 'FILLED':
        #             pass
        #             # print("LOOKIN 4 ", order)
        #             #active_orders.remove(order['o']['i'])
        #             # if order['o']['S'] == 'SELL':
        #             #         SHORT_current_position_amount = float(order['o']['q'])
        #             # if is_paper_trader == False:
        #             #     set_TPSL_v2(-1, SHORT_current_SL, SHORT_current_TP, order['o']['p'], order['o']['m'], order['o']['i'])
        #             # else:
        #             #     LONG_current_position_amount = float(order['o']['q'])
        #             # if is_paper_trader == False:
        #             #     set_TPSL_v2(1, LONG_current_SL, LONG_current_TP, order['o']['p'], order['o']['m'], order['o']['i'])

        #     case "ENTRY_ORDER_SHORT":
        #         if order['o']['x'] == 'TRADE' and order['o']['X'] == 'FILLED':
        #             pass
        #             # print("LOOKIN 4 ", order)
        #             # if order['o']['S'] == 'SELL':
        #             #     SHORT_current_position_amount = float(order['o']['q'])
        #             # if is_paper_trader == False:
        #             #     set_TPSL_v2(-1, SHORT_current_SL, SHORT_current_TP, order['o']['p'], order['o']['m'], order['o']['i'])
        #             # else:
        #             #     LONG_current_position_amount = float(order['o']['q'])
        #             # if is_paper_trader == False:
        #             #     set_TPSL_v2(1, LONG_current_SL, LONG_current_TP, order['o']['p'], order['o']['m'], order['o']['i'])

        #     # case "CLOSE_ORDER_LONG":
        #     #     print(order)
        #     #     if order['o']['x'] == 'TRADE' and order['o']['X'] == 'FILLED':
        #     #         self.rank_LONG -= 1
        #     # case "CLOSE_ORDER_SHORT":
        #     #     print(order)
        #     #     if order['o']['x'] == 'TRADE' and order['o']['X'] == 'FILLED':
        #     #         self.rank_SHORT -= 1

        #     case _:
        #         print("NOT LOOKIN 4 ", order)
    
    def on_order_trade_filled(self, order):
        match order['o']['c']:
            case "CLOSE_LIMIT_LONG":
                self.rank_LONG -= 1
            case "CLOSE_LIMIT_SHORT":
                self.rank_SHORT -= 1

    def on_account_update(self, balance, positions):
        for position in positions:
            if position['ps'] == "LONG":
                if round(float(position['pa']), 3) > round(self.base_trade_amount, 3):
                    print("********* LONG RANK IS:", self.rank_LONG)
                    response = self.trade_limit(True, 1, round(float(position['pa']) - self.base_trade_amount, 3), float(position['ep']))
            print("LONG break even price ", position['bep'])
                
            if position['ps'] == "SHORT":
                if round(abs(float(position['pa'])), 3) > round(self.base_trade_amount, 3):
                    print("********* SHORT RANK IS:", self.rank_SHORT)
                    response = self.trade_limit(True, -1, round(abs(float(position['pa'])) - self.base_trade_amount, 3), float(position['ep']))
            print("SHORT break even price ", position['bep'])
    
    def on_liquidation(self, order):
        print(":((((((((((((((( LIQUIDATED !", order)

        if order['o']['ps'] == "LONG":
            self.rank_LONG = 0
            self.last_order_time_LONG = dt.datetime.now(pytz.utc)
            self.last_order_price_LONG = 100000
            result = [x for x in self.open_orders if x.position_side == order['o']['ps'] and x.side == "SELL"]
            for order in result:
                self.open_orders.remove(order)
            print("<____" + self.name + "____> closed" + str(len(result)) + " trades " + "RESET LONG")
        else:
            self.rank_SHORT = 0
            self.last_order_time_SHORT = dt.datetime.now(pytz.utc)
            self.last_order_price_SHORT = 1
            result = [x for x in self.open_orders if x.position_side == order['o']['ps'] and x.side == "BUY"]
            for order in result:
                self.open_orders.remove(order)
            print("<____" + self.name + "____> closed" + str(len(result)) + " trades " + "RESET SHORT")
