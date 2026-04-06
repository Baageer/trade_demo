

class StopConfig:
    """
    止盈止损策略配置类
    """
    
    def __init__(self, 
                 profit_type=None, profit_value=None, 
                 loss_type=None, loss_value=None, 
                 time_stop=None):
        """
        初始化止盈止损配置
        
        Args:
            profit_type: 止盈类型，可选值：
                - 'percentage': 百分比止盈
                - 'price': 价格目标止盈
                - 'trailing': 移动止盈
            profit_value: 止盈值
                - percentage: 百分比（如 0.1 表示 10%）
                - price: 目标价格
                - trailing: 回撤百分比（如 0.05 表示 5%）
            loss_type: 止损类型，可选值：
                - 'percentage': 百分比止损
                - 'price': 价格目标止损
            loss_value: 止损值
                - percentage: 百分比（如 0.05 表示 5%）
                - price: 目标价格
            time_stop: 时间止损天数
        """
        self.profit_type = profit_type
        self.profit_value = profit_value
        self.loss_type = loss_type
        self.loss_value = loss_value
        self.time_stop = time_stop

    def check_profit_condition(self, current_price, entry_price, highest_price, hold_days=None):
        """
        检查止盈条件
        
        Args:
            current_price: 当前价格
            entry_price: 入场价格
            highest_price: 持有期间的最高价格
            hold_days: 持有天数，可选参数，用于检查时间止盈和时间止损条件
            
        Returns:
            tuple: (是否触发止盈, 止盈类型)
        """
        if self.profit_type is None:
            return False, None
        
        # 检查价格有效性
        if current_price is None or entry_price is None or highest_price is None:
            return False, None
        
        if entry_price <= 0:
            return False, None
        
        # 百分比止盈
        if self.profit_type == 'percentage':
            if self.profit_value is not None and self.profit_value > 0:
                try:
                    return (current_price - entry_price) / entry_price >= self.profit_value, 'percentage'
                except (ZeroDivisionError, ValueError):
                    return False, None
        
        # 价格目标止盈
        elif self.profit_type == 'price':
            if self.profit_value is not None and self.profit_value > 0:
                return current_price >= self.profit_value, 'price'
        
        # 移动止盈
        elif self.profit_type == 'trailing':
            if (self.profit_value is not None and self.profit_value > 0 and 
                highest_price > entry_price and highest_price > 0):
                try:
                    return (highest_price - current_price) / highest_price >= self.profit_value, 'trailing'
                except (ZeroDivisionError, ValueError):
                    return False, None
        
        return False, None
    


    def check_loss_condition(self, current_price, entry_price, hold_days, highest_price=None):
        """
        检查止损条件
        
        Args:
            current_price: 当前价格
            entry_price: 入场价格
            hold_days: 持有天数
            
        Returns:
            tuple: (是否触发止损, 止损类型)
        """
        if self.loss_type is None:
            return False, None
        
        # 检查持有天数有效性
        if hold_days is None or hold_days < 0:
            return False, None
        
        # 检查价格有效性
        if current_price is None or entry_price is None:
            return False, None
        
        if entry_price <= 0:
            return False, None
        
        # 百分比止损
        if self.loss_type == 'percentage':
            if self.loss_value is not None and self.loss_value > 0:
                try:
                    return (entry_price - current_price) / entry_price >= self.loss_value, 'percentage'
                except (ZeroDivisionError, ValueError):
                    return False, None
        
        # 价格目标止损
        elif self.loss_type == 'price':
            if self.loss_value is not None and self.loss_value > 0:
                return current_price <= self.loss_value, 'price'
        
        # 时间止损
        if self.time_stop is not None and self.time_stop > 0:
            return hold_days >= self.time_stop, 'time'
        
        return False, None