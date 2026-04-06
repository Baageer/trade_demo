import tushare as ts
import time
import sys
import ctypes
import os

def enable_ansi():
    if os.name == 'nt':
        kernel32 = ctypes.windll.kernel32
        hStdOut = kernel32.GetStdHandle(-11)  # 获取标准输入流的句柄
        hStdErr = kernel32.GetStdHandle(-12)  # 获取标准错误流的句柄
        
        # 启用 ENABLE_VIRTUAL_TERMINAL_PROCESSING 模式 (0x0004)
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(hStdOut, ctypes.byref(mode)):
            kernel32.SetConsoleMode(hStdOut, mode.value | 0x0004)
        if kernel32.GetConsoleMode(hStdErr, ctypes.byref(mode)):
            kernel32.SetConsoleMode(hStdErr, mode.value | 0x0004)

enable_ansi()

f = open('tstoken.txt')
tstoken = f.readline()
tstoken = tstoken.strip()
print(tstoken)
ts.set_token(tstoken)

rList = ['515710.SH', '159766.SZ','600522.SH','603939.SH' ] #, '603383', '000063'] #'002461',
#rList = ['603939.SH']

sleep_time = 10
if(len(sys.argv)) > 1:
    sleep_time = int(sys.argv[1])

print_string = ""
while (True):
    for item in rList:
        try:
            df = ts.realtime_quote(item,src="dc")
            #print(df.columns)
            price = float(df[['PRICE']].values[0][0])
            pre_close = float(df[['PRE_CLOSE']].values[0][0])
            volume = float(df[['VOLUME']].values[0][0])
            amount = float(df[['AMOUNT']].values[0][0])/100000000
            t = (price-pre_close)/pre_close

            print_string += str(price) + "  " + str(round(t*100,2)) + "  " + str(round(amount,4)) + '      '
            # print(price, round(t*100,2), volume, end="\t")
        except Exception as e:
            print_string += item + '  error \t' + str(e) 
    
    
    if (sleep_time <= 0):
        print_string_show = print_string +  "\t continue now? \r"
        print(print_string_show, end='')
        input()
        sys.stdout.write(f"\033[F")  # \033[F 上移一行, \033[{len(a)+3}C 右移到'A='后面
        sys.stdout.flush()
        print_string_show = print_string + "\t searching... \r"
        print(print_string_show, end='')
        
    else:
        sleep_count = sleep_time
        while(sleep_count):
            print_string_show = print_string +  "\t" + str(sleep_count) +"\r"
            print(print_string_show, end='')
            sleep_count -= 1
            time.sleep(1)

    print_string = ""

