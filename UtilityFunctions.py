import os

#@title Fee structure
Fee_Maker = 0.02
Fee_Taker = 0.05

maint_lookup_table = [
    (     50_000,  0.4,           0),
    (    250_000,  0.5,          50),
    (  1_000_000,  1.0,       1_300),
    ( 10_000_000,  2.5,      16_300),
    ( 20_000_000,  5.0,     266_300),
    ( 50_000_000, 10.0,   1_266_300),
    (100_000_000, 12.5,   2_516_300),
    (200_000_000, 15.0,   5_016_300),
    (300_000_000, 25.0,  25_016_300),
    (500_000_000, 50.0, 100_016_300),
]

def binance_btc_liq_balance(wallet_balance, contract_qty, entry_price):
    for max_position, maint_margin_rate_pct, maint_amount in maint_lookup_table:
        maint_margin_rate = maint_margin_rate_pct / 100
        liq_price = (wallet_balance + maint_amount - contract_qty*entry_price) / (abs(contract_qty) * (maint_margin_rate - (1 if contract_qty>=0 else -1)))
        base_balance = liq_price * abs(contract_qty)
        if base_balance <= max_position:
            break
    return round(liq_price, 1)
def binance_btc_liq_leverage(leverage, contract_qty, entry_price):
    global book_of_all_trades
    wallet_balance = round(abs(contract_qty) * entry_price / leverage,2)
    # print('[Wallet-balance-equivalent of %s] '%wallet_balance, end='')
    return wallet_balance, binance_btc_liq_balance(wallet_balance, contract_qty, entry_price)

def dir_maker(dir_name, parent_dir):
    path = os.path.join(parent_dir, dir_name)
    os.mkdir(path)
    path1 = os.path.join(path, "fetched_data")
    path2 = os.path.join(path, "listened_data")
    os.mkdir(path1)
    os.mkdir(path2)

def calculate_fee_value_nominal(position_value):
  return position_value * Fee_Maker / 100, position_value * Fee_Taker / 100

def calculate_fee_value_logreturn(price, amount, side):
  position_value = price * amount
  FT = price * amount * Fee_Taker / 100
  FM = price * amount * Fee_Maker / 100
  print("Position value ", position_value, " FM ", FM, " FT ", FT)
  print("Price to recoup FT + FM", (position_value + side * (FT + FM))/0.003)
  xx = (position_value + side * (FT + FM))/0.003