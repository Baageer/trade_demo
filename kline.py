import mplfinance as mpf
import pandas as pd
import numpy as np
from InterCandle import InterCandle

srcdata = r"./tmp_test/600016.SH_2016-01-01_2022-05-31.xls"
daily = pd.read_excel(srcdata, usecols = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17])

daily.index=daily.trade_date
daily = daily.iloc[100:200]
daily = daily.rename(index=pd.Timestamp)


# daily.drop(columns=["ts_code", "trade_date", "pre_close", "change", "pct_chg", "amount"], inplace=True)

# print(daily.info())

daily.columns=["ts_code", "trade_date","open", "high", "low", "close", "pre_close",
               "change", "pct_change", "volume", "amount","ma5","ma_v_5","ma20","ma_v_20","ma50","ma_v_50"]

daily.sort_index(inplace=True)
last_data = daily.iloc[-1]


if __name__ == '__main__':
    candle = InterCandle(daily)
    candle.idx_start = 0
    candle.idx_range = 100
    candle.refresh_texts(daily.iloc[50])
    candle.refresh_plot(0, 100)
