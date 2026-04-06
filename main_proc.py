from data_process import data_process
from choose_timing import choose_timing
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import make_interp_spline
from scipy import signal 

DEBUG = False
SHOWPLT = False


import warnings
warnings.filterwarnings("ignore")

def moving_average(interval, windowsize):
    window = np.ones(int(windowsize)) / float(windowsize)
    re = np.convolve(interval, window, 'same')
    return re

def show_trend_result(data):
    x = list(range(data.shape[0]))
    y = data["close_restore"]

    plt.plot(x, y, color='dimgrey')

    # num_peak_3 = signal.find_peaks(y, distance=10)
    # for ii in range(len(num_peak_3[0])):
    #     plt.plot(num_peak_3[0][ii], y[num_peak_3[0][ii]],'*',markersize=10)
    
    # for i in range(0, data.shape[0], 30):
    #     x_step = x[i:i+30]
    #     y_step = y[i:i+30]
    #     y_polyfit = np.poly1d(np.polyfit(x_step, y_step, 2))
    #     plt.plot(x_step, y_polyfit(x_step), color='green')

    # x_smooth = np.linspace(0, data.shape[0], int(data.shape[0]/2))
    # y_smooth = make_interp_spline(x, y)(x_smooth)
    # plt.plot(x_smooth, y_smooth, color='green')


    # y_av = moving_average(y, 12)
    # plt.plot(x, y_av, color='green')



    plt.show()




def show_plt(data, close_restore, ma1, ma2):
    x = list(range(data.shape[0]))
    y = data[close_restore]
    plt.plot(x, y, color='dimgrey')

    y = data[ma1]
    plt.plot(x, y, color='tab:blue')

    y = data[ma2]
    plt.plot(x, y, color='tab:green')

    # y = data["beta"]*100
    # plt.plot(x, y, color='black')

    D_count = 1
    S_count = 1
    flag = 0
    for index in list(range(data.shape[0])):
     
        if data['flag'][index] > 0 :
            x2 = index
            y2 = data[close_restore][index] 
            
            plt.scatter(x2, y2, color='red', s=10, hatch='*',label="Peaks")
            if data['flag'][index] == 1:
                flag = 1
                plt.text(x2, y2, "D"+str(D_count), size=8, family="Times new roman", color="black", style='italic', weight = "light")
                D_count+=1
            elif data['flag'][index] == 2:
                flag = 2
                plt.text(x2, y2, "K", size=8, family="Times new roman", color="black", style='italic', weight = "light")
            
            

        elif data['flag'][index] < 0 :
            x2 = index
            y2 = data[close_restore][index] 
            plt.scatter(x2, y2, color='darkgreen', s=10, hatch='*',label="Peaks")

            if flag == 1:
                plt.text(x2, y2, "S"+str(S_count), size=8, family="Times new roman", color="black", style='italic', weight = "light")
                S_count+=1
            elif flag == 2:
                plt.text(x2, y2, "S", size=8, family="Times new roman", color="black", style='italic', weight = "light")
            flag = 0

    plt.show()

datalist = ["600016.SH","600028.SH","600029.SH","600031.SH","600036.SH",
            "600048.SH","600104.SH","600196.SH","600276.SH","600519.SH",
            "600585.SH","600703.SH","600837.SH","601111.SH","601166.SH",
            "601186.SH","601211.SH","601288.SH","601318.SH","601328.SH",
            "601336.SH","601398.SH","601601.SH","601628.SH","601668.SH",
            "601688.SH","601800.SH","601818.SH","601857.SH","601888.SH",
            ]
datarow = ["601688.SH","601800.SH","601818.SH","601857.SH","601888.SH",]
dataone = ["601688.SH"]
dp_handle = data_process(datarow,
                         "", "", data_savedir="./tmp_test/")
ct_handle = choose_timing()
if __name__ == '__main__':
    print("main process.")
    # load data  data preprocess
    datadict = dp_handle.data_load(restore="pre")

    for codename in datadict:
        data = datadict[codename]
        # select timing
        # threshold_build = 0.02
        # threshold_hold = 0.0315
        # data = ct_handle.ma_trend_price(data, "ma5_restore", "ma20_restore")
        # data = ct_handle.rsrs(data)
        # data = ct_handle.rsrs_ma10_ma60(data)
        data.fillna(0,inplace=True)
        data = ct_handle.ma_trend_price(data, "close_restore", "ma10_restore")
        data = ct_handle.ma_trend_price_hold(data, "ma10_restore", "ma60_restore")

        # stock
        data1 = data[["close_restore", "ma5_restore", "ma10_restore", "ma20_restore","ma30_restore","ma60_restore",
                    "p_ma1", "p_ma2", "diff", "build", "beta",  "hold"]].copy()
        data1['flag'] = 0
        data1['position'] = 0
        data1['peak'] = 0

        flag = 0
        position = 0 
        
        max_profit = 0
        stock_price = 0
        sum_price = 0
        
        D_count = 1
        S_count = 1
        Gain_count = 0
        
        for index, item in enumerate(data1["build"]):
            
            if  index < 60+20  or index==len(data1["build"])-1 or item is None : continue

            p_ma1 = data1["p_ma1"][index]
            p_ma2 = data1["p_ma2"][index]
            diff_0 = data1["diff"][index-1]
            diff_1 = data1["diff"][index]
            build = data1["build"][index]
            hold = data1["hold"][index]
            beta = data1["beta"][index]
            close_restore = data1["close_restore"][index]
            ma20_restore = data1["ma20_restore"][index]
            ma30_restore = data1["ma30_restore"][index]
            ma60_restore = data1["ma60_restore"][index]
            

            if position==0 :
                # print(build)
                if build == 1 and beta >0.005 and hold==1:
                    if DEBUG:
                        print("D",D_count, p_ma1, p_ma2, diff_0, diff_1)
                    D_count+=1
                    flag = 1
                    data1.loc[index+1,'flag'] = 1
                    data1.loc[index+1,'position'] = 1
                    stock_price=close_restore
                    position = 1
                    max_profit = 0
                elif build == 2:
                    flag = 2
                    data1.loc[index+1,'flag'] = 2
                    data1.loc[index+1,'position'] = 2
                    stock_price=close_restore
                    position = 1
                    max_profit = 0
                
            elif position>0:
                # stop gain
                if flag == 1:
                    profit_stock = (close_restore-stock_price)/stock_price
                    if profit_stock > max_profit: max_profit=profit_stock
                    stop_gain_flag = True if (max_profit >0.15 and close_restore < ma30_restore) else False
                    stop_loss_flag = True if (profit_stock <-0.05) else False
                elif flag == 2:
                    profit_stock = (stock_price-close_restore)/stock_price
                    if profit_stock > max_profit: max_profit=profit_stock
                    stop_gain_flag = True if (max_profit>0.2 and close_restore > ma30_restore) else False
                    stop_loss_flag = True if (profit_stock <-0.05) else False

                if stop_gain_flag or stop_loss_flag or hold==0:
                    data1.loc[index+1,'flag'] = -1
                    data1.loc[index+1,'position'] = 0
                    position = 0
                    if flag == 1:

                        sum_price += profit_stock
                        if DEBUG:
                            print("S", S_count, profit_stock, "\tsum_price  " , sum_price)
                            print(p_ma1, p_ma2, diff_1)
                            print()
                        S_count += 1
                        if profit_stock > 0:
                            Gain_count += 1
                elif build==0:
                    data1.loc[index+1,'position'] = position

        
        print(codename, "sum_price:  ",sum_price, "\tOpenTimes: ",D_count, "\tGainTimes: ", Gain_count)
        if SHOWPLT:
            show_plt(data1, "close_restore", "ma30_restore", "ma60_restore")

        show_trend_result(data1)

        # stop gain/loss

        # calculate price

