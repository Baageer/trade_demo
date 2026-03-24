import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils import ArgumentParser, ConfigLoader, LOG

if __name__ == "__main__":
    argument_parser = ArgumentParser()
    args = argument_parser.parse_arguments()
    config_loader = ConfigLoader(args.config)

    config = config_loader.load_config()

    # dataprocess: loaddata calculate pre&post
    # strategy: target&time
    # account: buy&sell profit&loss 
    # trader = Trade(config)
    # trader.run(data_source, strategy, test_account)
    # test_account.save_trade_history_to_excel()
    # test_account.show()