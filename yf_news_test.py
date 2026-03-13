import yfinance as yf
ticker = yf.Ticker("7203.T")
news = ticker.news
for n in news[:5]:
    print(n.get('title'), n.get('providerPublishTime'))
