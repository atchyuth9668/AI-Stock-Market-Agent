import yfinance as yf

stock = yf.Ticker("AAPL")

print("Company :", stock.info.get("longName"))
print("Price   :", stock.info.get("currentPrice"))
print("High    :", stock.info.get("dayHigh"))
print("Low     :", stock.info.get("dayLow"))
print("Volume  :", stock.info.get("volume"))