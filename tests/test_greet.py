from dotenv import load_dotenv
load_dotenv()

from greet_lambda import lambda_handler

# day_before モード（3日以内のリマインド）
resp = lambda_handler({"mode":"remind","days":1}, None)
print(resp)

# 通常モード
resp = lambda_handler({"mode":"start_notice"}, None)
print(resp)

# 通常モード
resp = lambda_handler({"mode":"end_notice"}, None)
print(resp)
