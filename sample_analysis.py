import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
import datetime

def fetch_and_analyze_stock(ticker: str, start_date: str, end_date: str):
    """
    指定した銘柄の株価データを取得し、簡単な移動平均線を追加してグラフ化する
    """
    print(f"[{ticker}] の株価データを取得中...")
    
    # yfinanceを使って株価データを取得（内部的にYahoo FinanceのAPI/HTMLをスクレイピング）
    df = yf.download(ticker, start=start_date, end=end_date)
    
    if df.empty:
        print("データを取得できませんでした。ティッカーシンボルを確認してください。")
        return None

    # pandasの機能を使って簡単な分析（20日と50日の単純移動平均線を計算）
    print("移動平均線を計算中...")
    # マルチインデックスになる場合があるため、明示的に'Close'列を指定
    close_prices = df['Close']
    if isinstance(close_prices, pd.DataFrame):
        close_prices = close_prices[ticker]
        
    df['SMA_20'] = close_prices.rolling(window=20).mean()
    df['SMA_50'] = close_prices.rolling(window=50).mean()

    # matplotlibを用いてデータを可視化
    print("グラフを描画しています...")
    plt.figure(figsize=(12, 6))
    plt.plot(df.index, close_prices, label='Close Price', color='black', alpha=0.6)
    plt.plot(df.index, df['SMA_20'], label='20-Day SMA', color='orange')
    plt.plot(df.index, df['SMA_50'], label='50-Day SMA', color='blue')
    
    plt.title(f'{ticker} Stock Price & Moving Averages')
    plt.xlabel('Date')
    plt.ylabel('Price')
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.5)

    # グラフを保存
    output_filename = f"{ticker.replace('.', '_')}_analysis.png"
    plt.savefig(output_filename, bbox_inches='tight')
    plt.close()
    
    print(f"分析結果のグラフを '{output_filename}' に保存しました！")
    return df

if __name__ == "__main__":
    # 例：日本の銘柄（トヨタ自動車: 7203.T）、アメリカの銘柄（Apple: AAPL）などを指定可能
    target_ticker = '7203.T'  
    
    # 過去1年分のデータを見る
    end = datetime.date.today()
    start = end - datetime.timedelta(days=365)
    
    df_result = fetch_and_analyze_stock(target_ticker, start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d'))
    
    if df_result is not None:
        print("\n直近5日間のデータ:")
        print(df_result.tail())
