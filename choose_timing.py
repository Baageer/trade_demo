
from sklearn.linear_model import LinearRegression
import numpy as np



class choose_timing():
    def __init__(self):
        pass

    def ma_trend(self, data, ma1, ma2, threshold_build = 0.001,threshold_hold = 0.00315):
        data["p_ma1"] = None
        data["p_ma2"] = None
        data["diff"] = None
        data["build"] = 0
        for index, item in enumerate(data[ma1]):
            if index == 0: continue
            ma1_0 = data[ma1][index-1]
            ma1_1 = data[ma1][index]
            ma2_0 = data[ma2][index-1]
            ma2_1 = data[ma2][index]
            if ma1_0 is None or ma1_1 is None or ma2_0 is None or ma2_1 is None:
                continue

            
            p_ma1 = (ma1_1 - ma1_0)/ma1_0
            p_ma2 = (ma2_1 - ma2_0)/ma2_0
            diff = p_ma1 - p_ma2
            data.loc[index,'p_ma1'] = p_ma1
            data.loc[index,'p_ma2'] = p_ma2
            data.loc[index,'diff'] = diff
            # data.loc[index,'diff'] = (ma5_1 - ma20_0)/ma5_0
            

            if diff > threshold_build :
                
                if p_ma1 >0 and p_ma2 > 0:
                    data.loc[index, 'build'] = 1
                elif p_ma1<0:
                    data.loc[index, 'build'] = 2
            elif diff < -threshold_hold:
                if p_ma2 < 0.003:
                    data.loc[index, 'build'] = -1
            elif diff<threshold_hold and diff>-threshold_hold:
                data.loc[index, 'build'] = 0

            
        
        return data
    
    def ma_trend_price_hold(self, data, ma1, ma2, threshold_build = 0.0,threshold_hold = 0.002):
        def calculate_beta(df, window=18):
            if df.shape[0] < window :
                return np.nan
            x = np.array(list(range(1,N+1)))
            y = df[ma2].values
  
            beta = LinearRegression().fit(x.reshape(-1, 1), y).coef_[0]
            return beta
        
        N = 15 #计算斜率时的数据点个数

        data['beta'] = [calculate_beta(df,window=N) for df in data.rolling(N)]

        data["hold"] = 0

        for index, item in enumerate(data[ma1]):
            if index == 0: continue
            ma1_0 = data[ma1][index-1]
            ma1_1 = data[ma1][index]
            ma2_0 = data[ma2][index-1]
            ma2_1 = data[ma2][index]
            if ma1_0 is None or ma1_1 is None or ma2_0 is None or ma2_1 is None:
                continue

            # print(data["ma5"][index-1], data["ma5"][index], data["ma20"][index-1], data["ma20"][index-1],)
            p_ma1 = (ma1_1 - ma1_0)/ma1_0
            p_ma2 = (ma2_1 - ma2_0)/ma2_0
            diff = (ma1_1 - ma2_1)/ma2_1

            # print(index, p_ma1, p_ma2, diff)

            if (diff > -0.03 and diff <0.5) :
                data.loc[index,'hold'] = 1
        
        return data
    
    def ma_trend_price(self, data, ma1, ma2, threshold_build = 0.03,threshold_hold = 0.002):
        
            
        data["p_ma1"] = None
        data["p_ma2"] = None
        data["diff"] = None
        data["build"] = 0

        # 使用iterrows()遍历，获取正确的索引
        for idx, row in data.iterrows():
            # 跳过第一行和最后一行
            if idx == data.index[0] or idx == data.index[-1]:
                continue
            
            # 获取前一行的索引
            prev_idx = data.index[data.index.get_loc(idx) - 1]
            
            # 获取当前行和前一行的值
            ma1_0 = data.loc[prev_idx, ma1]
            ma1_1 = data.loc[idx, ma1]
            ma2_0 = data.loc[prev_idx, ma2]
            ma2_1 = data.loc[idx, ma2]

            
            if ma1_0 is None or ma1_1 is None or ma2_0 is None or ma2_1 is None:
                continue

            p_ma1 = (ma1_1 - ma1_0)/ma1_0
            p_ma2 = (ma2_1 - ma2_0)/ma2_0
            diff = (ma1_1 - ma2_1)/ma2_1
            data.loc[idx,'p_ma1'] = p_ma1
            data.loc[idx,'p_ma2'] = p_ma2
            data.loc[idx,'diff'] = diff


            if diff > -threshold_build :
                # print(ma1_0, ma1_1, ma2_0, ma2_1, diff, p_ma1, p_ma2, )
                if p_ma1 >0 and p_ma2 > 0.0015:
                    # print(p_ma2)
                    data.loc[idx, 'build'] = 1
                elif p_ma1<0:
                    data.loc[idx, 'build'] = 0
            elif diff < -threshold_hold:
                if p_ma2 < -0.001:
                    data.loc[idx, 'build'] = -1
            elif diff<threshold_hold and diff>-threshold_hold:
                data.loc[idx, 'build'] = 0
        
        return data
    

    def rsrs(self, data):
        
        def calculate_beta(df, window=18):
            if df.shape[0] < window:
                return np.nan
            x = df['low'].values
            y = df['high'].values
            beta = LinearRegression().fit(x.reshape(-1, 1), y).coef_[0]
            return beta
        
        N = 18 #计算斜率时的数据点个数
        data = data.dropna().reset_index(drop=True)
        data['beta'] = [calculate_beta(df,window=N) for df in data.rolling(N)]
        data.tail(20)
        buy_thre = 1.0  # 买入阈值
        sell_thre = 0.8 # 卖出阈值

        data1 = data.dropna().copy().reset_index(drop=True)
        data1["p_ma1"] = None
        data1["p_ma2"] = None
        data1["diff"] = None
        data1['build'] = 0 # 买卖标记，买入：1，卖出：-1
        for i in range(1, data1.shape[0]-1):
            beta = data1.loc[i,'beta']
            # print(beta)
            if (beta > buy_thre):
                data1.loc[i,'build'] = 1
            elif (beta < sell_thre):
                data1.loc[i,'build'] = -1

        return data1
    

    def rsrs_ma10_ma60(self, data):
        
        def calculate_beta(df, window=18):
            if df.shape[0] < window:
                return np.nan
            x = df['ma10_restore'].values
            y = df['ma60_restore'].values
            beta = LinearRegression().fit(x.reshape(-1, 1), y).coef_[0]
            return beta
        
        N = 20 #计算斜率时的数据点个数
        data = data.dropna().reset_index(drop=True)
        data['beta'] = [calculate_beta(df,window=N) for df in data.rolling(N)]
        data.tail(20)
        buy_thre = -0.5  # 买入阈值
        sell_thre = 0.2 # 卖出阈值

        data1 = data.dropna().copy().reset_index(drop=True)
        data1["p_ma1"] = None
        data1["p_ma2"] = None
        data1["diff"] = None
        data1['build'] = 0 # 买卖标记，买入：1，卖出：-1
        for i in range(1, data1.shape[0]-1):
            
            beta = data1.loc[i,'beta']
            # print(i, data1.loc[i,'close_restore'], beta)
            # print(beta)
            if (beta < buy_thre):
                data1.loc[i,'build'] = 1
            elif (beta > sell_thre):
                data1.loc[i,'build'] = -1

        return data1
    
    def break_through(self, data, ma1, ma2):
        def calculate_beta(df, window=18):
            if df.shape[0] < window:
                return np.nan
            x = df['ma20_restore'].values
            y = df["ma60_restore"].values
            beta = LinearRegression().fit(x.reshape(-1, 1), y).coef_[0]
            return beta
        
        N = 20 #计算斜率时的数据点个数
        data = data.dropna().reset_index(drop=True)
        data['beta'] = [calculate_beta(df,window=N) for df in data.rolling(N)]
        data["p_ma1"] = None
        data["p_ma2"] = None
        data["diff"] = None
        data["build"] = 0

        for index, item in enumerate(data[ma1]):
            if index == 0: continue
            ma1_0 = data[ma1][index-1]
            ma1_1 = data[ma1][index]
            ma2_0 = data[ma2][index-1]
            ma2_1 = data[ma2][index]
            beta = data["beta"][index]

            if ma1_0 is None or ma1_1 is None or ma2_0 is None or ma2_1 is None:
                continue

            if ma1_1 > ma2_1 and beta>0.4:
                data.loc[index, 'build'] = 1
            elif beta <0.2:
                data.loc[index, 'build'] = -1

            # print(ma1_1-ma2_1, data["beta"][index])

        return data