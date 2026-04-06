import pandas as pd
from tqdm import tqdm


class account:
    def __init__(self, name, start_capital):
        self.name = name
        self.start_capital = start_capital
        self.left_captial = start_capital
        self.value = start_capital
        self.holding = {}
        self.trade_history = pd.DataFrame(columns=['trade_date','trade_type','ts_code','cost_price','quality'])
        # self.trade_history.columns=['trade_date','trade_type','ts_code','cost_price','quality']

    def show(self):
        self.update_holding()
        tqdm.write('-----------------------------------')
        tqdm.write(f"name:       {self.name}")
        tqdm.write(f"start_cap:  {self.start_capital}")
        tqdm.write(f"left_cap:   {self.left_captial}")
        tqdm.write(f"value:      {self.value}")
        tqdm.write("holding:   ")
        tqdm.write("[")
        for hkey in self.holding.keys():
            tqdm.write(f"     {self.holding[hkey]}")
        tqdm.write("]")
        tqdm.write('-----------------------------------')
        # ttt = input()

    def update_holding(self, currentdata=None):
        sum_amount = 0
        for hkey in self.holding.keys():
            ts_code = self.holding[hkey]['ts_code']
            # cp_temp = currentdata[currentdata["ts_code"]==hkey]["close"] 
            # 止盈
            # 止损
            # 更新现价
            self.holding[hkey]["current_price"] = self.holding[hkey]["cost_price"]
            sum_amount += self.holding[hkey]["current_price"] * self.holding[hkey]["quality"]
        self.value = self.left_captial+sum_amount


    def add_trade_history(self, append_dataframe):
        print(append_dataframe)
        self.trade_history=self.trade_history._append(append_dataframe,ignore_index=True)


    def save_trade_history_to_excel(self,excel_name="trade_history.xlsx"):
        #print(self.trade_history.shape)
        with pd.ExcelWriter(excel_name) as writer:
            self.trade_history.to_excel(writer, index=False)

    #"[trade_date, trade_type, ts_code, cost_price, quality, pct_chg, ]"
    def update_trade(self, trade_item):

        datat = trade_item["trade_date"]
        trade_type = trade_item["trade_type"]
        code = trade_item["ts_code"]
        cost_price = trade_item["cost_price"]
        quality = trade_item["quality"]
        pct_chg = trade_item["pct_chg"]
        amount = cost_price * quality
        #print('trade_df columns:', self.trade_history.columns)
        trade_df = pd.DataFrame([[datat,trade_type,code,cost_price,quality]], columns=self.trade_history.columns)
        #print(pd.Series([datat, trade_type, code, cost_price, quality]))
        if trade_type == "B":
            if self.left_captial > amount:

                if pct_chg > 7.0 or cost_price>100:
                    tqdm.write(f"error: pct_chg: {pct_chg}")
                    return False

                if code in self.holding.keys():
                    # 加仓
                    # self.left_captial = self.left_captial - amount
                    # holding_price = self.holding[code]["cost_price"]
                    # holding_quality = self.holding[code]["quality"]
                    # avg_price = (holding_price*holding_quality+amount)/(holding_quality+quality)
                    # self.holding[code]["cost_price"] = avg_price
                    # self.holding[code]["quality"] += quality

                    # 继续持有
                    if(self.holding[code]["quality"]==0):
                        self.left_captial = self.left_captial - amount
                        self.holding[code]["trade_date"] = datat
                        self.holding[code]["trade_type"] = trade_type
                        self.holding[code]["cost_price"] = cost_price
                        self.holding[code]["quality"] = quality
                        self.add_trade_history(trade_df)

                    elif(self.holding[code]["quality"]==100):
                        pass
                else:
                    self.left_captial = self.left_captial - amount
                    self.holding[code] = trade_item
                    self.holding[code]["profit_loss"] = 0
                    self.holding[code]["profit_loss_pct"] = 0
                    self.holding[code]["trade_times"] = 0
                    self.holding[code]["profit_times"] = 0
                    self.add_trade_history(trade_df)
                    # self.show()
                return True
            else:
                # print("ERROR: left_captial less than amount")
                return False
        elif trade_type == "S":
            if code in self.holding.keys():
                holding_price = self.holding[code]["cost_price"]
                holding_quality = self.holding[code]["quality"]
                if holding_quality > quality:     #sell part
                    avg_price = (holding_price*holding_quality-amount)/(holding_quality-quality)
                    self.holding[code]["cost_price"] = avg_price
                    self.holding[code]["quality"] -= quality
                    self.left_captial = self.left_captial + amount
                    self.add_trade_history(trade_df)
                    # self.show()
                elif holding_quality == quality:  #sell all
                    self.holding[code]["cost_price"] = 0
                    self.holding[code]["quality"] = 0
                    self.holding[code]["profit_loss"] += amount - holding_price*holding_quality
                    self.holding[code]["profit_loss_pct"] += amount/(holding_price*holding_quality) - 1
                    self.holding[code]["trade_times"] += 1
                    if amount>holding_price*holding_quality:
                        self.holding[code]["profit_times"] += 1
                    self.left_captial = self.left_captial + amount
                    self.add_trade_history(trade_df)
                    # self.show()
                else:
                    # print("ERROR: holding_quality less than quality")
                    return False
            else:
                # print("ERROR: code not in account holdings")
                return False
