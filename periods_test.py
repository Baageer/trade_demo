import sys
import numpy as np
from data_process import data_process

from scipy.fftpack import fft, fftfreq
from statsmodels.tsa.stattools import acf

def fft_test(data_values):
    fft_series = fft(data_values)
    power = np.abs(fft_series)
    sample_freq = fftfreq(fft_series.size)
    
    pos_mask = np.where(sample_freq > 0)
    freqs = sample_freq[pos_mask]
    powers = power[pos_mask]
    
    top_k_seasons = 3
    # top K=3 index
    top_k_idxs = np.argpartition(powers, -top_k_seasons)[-top_k_seasons:]
    top_k_power = powers[top_k_idxs]
    fft_periods = (1 / freqs[top_k_idxs]).astype(int)
    
    print(f"top_k_power: {top_k_power}")
    print(f"fft_periods: {fft_periods}")

    # Expected time period
    for lag in fft_periods:
        # lag = fft_periods[np.abs(fft_periods - time_lag).argmin()]
        acf_score = acf(data_values, nlags=lag)[-1]
        print(f"lag: {lag} fft acf: {acf_score}")
    
    
    expected_lags = np.array([30,60,120,360,450,600]).astype(int)
    for lag in expected_lags:
        acf_score = acf(data_values, nlags=lag, fft=False)[-1]
        print(f"lag: {lag} expected acf: {acf_score}")




if __name__ == "__main__":
    data_hd = data_process(["002508.SZ"],
                         "2016-01-01", "2024-12-31", data_savedir="./tmp_test/")
    
    tradedata = data_hd.data_load(filetime="2016-01-01_2024-12-31", restore="pre")
    # print(tradedata["002508.SZ"]["close_restore"].describe())
    close_res = tradedata["002508.SZ"]["close_restore"]

    fft_test(close_res.values)