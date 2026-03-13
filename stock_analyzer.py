import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import gridspec
from ta.trend import SMAIndicator, EMAIndicator, MACD
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands
import datetime
import os
import requests
from bs4 import BeautifulSoup

# 日本語フォント対応 (Windows向け設定)
plt.rcParams['font.family'] = 'Meiryo'

def fetch_fundamental_data(ticker_symbol):
    """
    指定された銘柄のファンダメンタル指標を取得する
    """
    ticker = yf.Ticker(ticker_symbol)
    
    # 取得に時間がかかる場合があるのでエラーハンドリングを考慮
    try:
        info = ticker.info
    except Exception as e:
        print(f"ファンダメンタル情報の取得に失敗しました: {e}")
        return {}
    
    fundamentals = {
        "銘柄名": info.get("shortName", "N/A"),
        "セクター": info.get("sector", "N/A"),
        "産業": info.get("industry", "N/A"),
        "時価総額": info.get("marketCap", "N/A"),
        "PER (実績)": info.get("trailingPE", "N/A"),
        "PER (予想)": info.get("forwardPE", "N/A"),
        "PBR": info.get("priceToBook", "N/A"),
        "配当利回り": info.get("dividendYield", "N/A"),
        "ROE": info.get("returnOnEquity", "N/A"),
        "ROA": info.get("returnOnAssets", "N/A"),
        "事業概要": (info.get("longBusinessSummary", "N/A")[:150] + "...") if info.get("longBusinessSummary") else "N/A"
    }
    return fundamentals

def fetch_financial_statements(ticker_symbol: str) -> dict:
    """
    指定された銘柄の財務諸表(CF, BS, PL)から主要な指標を抽出する
    """
    ticker = yf.Ticker(ticker_symbol)
    financial_data = {}
    
    try:
        # キャッシュフロー
        cf = ticker.cashflow
        if cf is not None and not cf.empty:
            # 最新の期別データを取得
            latest_date = cf.columns[0]
            financial_data["決算期"] = latest_date.strftime('%Y-%m-%d')
            
            # 営業CFやフリーCFの取得 (yfinanceの項目名は変動しやすい点に注意)
            if "Operating Cash Flow" in cf.index:
                financial_data["営業CashFlow"] = cf.loc["Operating Cash Flow", latest_date]
            elif "OperatingCashFlow" in cf.index:
                financial_data["営業CashFlow"] = cf.loc["OperatingCashFlow", latest_date]
                
            if "Free Cash Flow" in cf.index:
                financial_data["FreeCashFlow"] = cf.loc["Free Cash Flow", latest_date]
            elif "FreeCashFlow" in cf.index:
                financial_data["FreeCashFlow"] = cf.loc["FreeCashFlow", latest_date]
                
        # バランスシート
        bs = ticker.balance_sheet
        if bs is not None and not bs.empty:
            latest_date = bs.columns[0]
            if "Total Assets" in bs.index:
                financial_data["総資産"] = bs.loc["Total Assets", latest_date]
            elif "TotalAssets" in bs.index:
                financial_data["総資産"] = bs.loc["TotalAssets", latest_date]
                
            if "Total Liabilities Net Minority Interest" in bs.index:
                financial_data["総負債"] = bs.loc["Total Liabilities Net Minority Interest", latest_date]
            elif "TotalLiabilitiesNetMinorityInterest" in bs.index:
                financial_data["総負債"] = bs.loc["TotalLiabilitiesNetMinorityInterest", latest_date]
                
            if "Total Equity Gross Minority Interest" in bs.index:
                financial_data["純資産"] = bs.loc["Total Equity Gross Minority Interest", latest_date]
            elif "TotalEquityGrossMinorityInterest" in bs.index:
                financial_data["純資産"] = bs.loc["TotalEquityGrossMinorityInterest", latest_date]
                
        # 損益計算書 (Financials)
        pl = ticker.financials
        if pl is not None and not pl.empty:
            latest_date = pl.columns[0]
            if "Total Revenue" in pl.index:
                financial_data["総売上高"] = pl.loc["Total Revenue", latest_date]
            elif "TotalRevenue" in pl.index:
                financial_data["総売上高"] = pl.loc["TotalRevenue", latest_date]
                
            if "Net Income" in pl.index:
                financial_data["純利益"] = pl.loc["Net Income", latest_date]
            elif "NetIncome" in pl.index:
                financial_data["純利益"] = pl.loc["NetIncome", latest_date]
                
    except Exception as e:
        print(f"財務諸表の取得に失敗しました: {e}")
        
    return financial_data

def fetch_technical_data(ticker_symbol, period="1y"):
    """
    過去の価格データを取得し、テクニカル指標を計算する
    """
    df = yf.download(ticker_symbol, period=period)
    
    if df.empty:
        return None
        
    # 最新のyfinanceはMultiIndexを返すことがあるため、終値(Close)のみを抽出
    if isinstance(df.columns, pd.MultiIndex):
        close_col = df['Close'].iloc[:, 0]
    else:
        close_col = df['Close']
        
    df_tech = pd.DataFrame(index=df.index)
    df_tech['Close'] = close_col
    
    # 欠損値補間（taライブラリのエラー防止）
    df_tech['Close'] = df_tech['Close'].ffill()

    # 移動平均 (SMA, EMA)
    df_tech['SMA_20'] = SMAIndicator(close=df_tech['Close'], window=20).sma_indicator()
    df_tech['SMA_50'] = SMAIndicator(close=df_tech['Close'], window=50).sma_indicator()
    df_tech['EMA_20'] = EMAIndicator(close=df_tech['Close'], window=20).ema_indicator()
    
    # RSI
    df_tech['RSI_14'] = RSIIndicator(close=df_tech['Close'], window=14).rsi()
    
    # MACD
    macd = MACD(close=df_tech['Close'])
    df_tech['MACD_Line'] = macd.macd()
    df_tech['MACD_Signal'] = macd.macd_signal()
    df_tech['MACD_Diff'] = macd.macd_diff()
    
    # ボリンジャーバンド
    bb = BollingerBands(close=df_tech['Close'], window=20, window_dev=2)
    df_tech['BB_High'] = bb.bollinger_hband()
    df_tech['BB_Low'] = bb.bollinger_lband()
    
    return df_tech

def create_advanced_chart(ticker_symbol, df_tech):
    """
    テクニカル指標を含むチャートを描画・保存する
    """
    fig = plt.figure(figsize=(14, 12))
    gs = gridspec.GridSpec(3, 1, height_ratios=[3, 1, 1], hspace=0.3)
    
    # 1. 価格, 移動平均線, ボリンジャーバンド
    ax1 = plt.subplot(gs[0])
    ax1.plot(df_tech.index, df_tech['Close'], label='Close (終値)', color='black', linewidth=1.5)
    ax1.plot(df_tech.index, df_tech['SMA_20'], label='SMA 20', color='orange', alpha=0.8)
    ax1.plot(df_tech.index, df_tech['SMA_50'], label='SMA 50', color='blue', alpha=0.8)
    
    ax1.plot(df_tech.index, df_tech['BB_High'], label='BB High (+2σ)', color='gray', linestyle='dashed', alpha=0.5)
    ax1.plot(df_tech.index, df_tech['BB_Low'], label='BB Low (-2σ)', color='gray', linestyle='dashed', alpha=0.5)
    ax1.fill_between(df_tech.index, df_tech['BB_Low'], df_tech['BB_High'], color='gray', alpha=0.1)
    
    ax1.set_title(f'[{ticker_symbol}] Price & Moving Averages', fontsize=14)
    ax1.set_ylabel('Price')
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)

    # 2. RSI
    ax2 = plt.subplot(gs[1], sharex=ax1)
    ax2.plot(df_tech.index, df_tech['RSI_14'], label='RSI 14', color='purple')
    ax2.axhline(70, color='red', linestyle='dashed', alpha=0.5)
    ax2.axhline(30, color='green', linestyle='dashed', alpha=0.5)
    ax2.fill_between(df_tech.index, 70, 30, color='purple', alpha=0.05)
    ax2.set_title('Relative Strength Index (RSI)', fontsize=12)
    ax2.set_ylabel('RSI (%)')
    ax2.legend(loc='upper left')
    ax2.grid(True, alpha=0.3)
    
    # 3. MACD
    ax3 = plt.subplot(gs[2], sharex=ax1)
    ax3.plot(df_tech.index, df_tech['MACD_Line'], label='MACD Line', color='blue')
    ax3.plot(df_tech.index, df_tech['MACD_Signal'], label='Signal Line', color='orange')
    
    # MACDヒストグラムの色分け（正なら緑、負なら赤）
    colors = ['green' if val >= 0 else 'red' for val in df_tech['MACD_Diff']]
    ax3.bar(df_tech.index, df_tech['MACD_Diff'], label='MACD Histogram', color=colors, alpha=0.5)
    
    ax3.set_title('MACD', fontsize=12)
    ax3.set_xlabel('Date')
    ax3.legend(loc='upper left')
    ax3.grid(True, alpha=0.3)
    
    # 保存
    filename = f"{ticker_symbol.replace('.', '_')}_technical_analysis.png"
    plt.savefig(filename, bbox_inches='tight')
    plt.close()
    
    return filename

def fetch_recent_disclosures(ticker_symbol: str, limit: int = 5) -> list:
    """
    株探(Kabutan)から特定の銘柄の直近の適時開示情報（TDnet）を取得する
    """
    code = ticker_symbol.replace('.T', '')
    url = f"https://kabutan.jp/stock/news?code={code}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    disclosures = []
    try:
        res = requests.get(url, headers=headers, timeout=10)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        
        news_table = soup.find('table', class_='s_news_list')
        if not news_table:
            return disclosures
            
        for row in news_table.find_all('tr'):
            cols = row.find_all('td')
            if not cols:
                continue
            
            time_text = cols[0].text.strip()
            a_tag = row.find('a')
            if a_tag:
                title = a_tag.text.strip()
                href = a_tag.get('href')
                link = "https://kabutan.jp" + href if href.startswith('/') else href
                
                # 適時開示（PDF）のリンクのみを抽出（あるいは全ニュースを含めるかはお好みですが、ここではTDnet目的で開示情報メインとします）
                # ただし、Kabutanのニュース一覧にはニュース記事も混ざるため、すべて取得しておき上位limit件を返す形とします。
                # より厳密に適時開示のみにする場合は '/disclosures/pdf/' が含まれるリンクに絞ります。
                if '/disclosures/pdf/' in link:
                    disclosures.append({
                        "time": time_text,
                        "title": title,
                        "url": link
                    })
                    
                if len(disclosures) >= limit:
                    break
    except Exception as e:
        print(f"適時開示情報の取得に失敗しました: {e}")
        
    return disclosures

def analyze_stock_as_text(ticker_symbol: str) -> str:
    """
    指定銘柄のファンダメンタルとテクニカル分析を行い、結果をテキスト（Markdown形式）で返す。
    """
    result_lines = []
    result_lines.append(f"# {ticker_symbol} の分析結果\n")
    
    fundamentals = fetch_fundamental_data(ticker_symbol)
    result_lines.append("## ファンダメンタル指標")
    for key, value in fundamentals.items():
        if value == "N/A" or value is None:
            result_lines.append(f"- **{key}**: N/A")
        elif isinstance(value, float):
            if "時価総額" in key:
                result_lines.append(f"- **{key}**: {value:,.0f}")
            else:
                result_lines.append(f"- **{key}**: {value:.2f}")
        else:
            result_lines.append(f"- **{key}**: {value}")
            
    result_lines.append("\n## テクニカル分析")
    df_tech = fetch_technical_data(ticker_symbol, period="1y")
    
    if df_tech is not None:
        latest = df_tech.iloc[-1]
        result_lines.append(f"- **最新日付**: {latest.name.strftime('%Y-%m-%d')}")
        result_lines.append(f"- **終値**: {latest['Close']:.2f}")
        result_lines.append(f"- **SMA 20**: {latest['SMA_20']:.2f} ({(latest['Close']/latest['SMA_20'] - 1)*100:+.2f}%)")
        rsi_status = "(買われすぎ)" if latest['RSI_14'] > 70 else ("(売られすぎ)" if latest['RSI_14'] < 30 else "")
        result_lines.append(f"- **RSI 14**: {latest['RSI_14']:.2f} {rsi_status}")
        result_lines.append(f"- **MACD**: {latest['MACD_Line']:.2f} (Signal: {latest['MACD_Signal']:.2f})")
        
        # グラフ作成と保存
        filename = create_advanced_chart(ticker_symbol, df_tech)
        # 絶対パスに変換しておく（Difyなどの環境が異なる場合を考慮）
        abs_path = os.path.abspath(filename)
        # Windowsのパス区切り文字をスラッシュに統一しておくとMarkdownで扱いやすい場合があるが、まずはそのまま
        result_lines.append(f"\nテクニカル分析のチャート画像が以下のパスに保存されました:\n`{abs_path}`")
    else:
        result_lines.append("価格データの取得に失敗しました。")
        
    # 3. 財務状態・キャッシュフロー
    result_lines.append("\n## 財務状態・キャッシュフロー")
    financial_stats = fetch_financial_statements(ticker_symbol)
    
    # 通貨単位の取得 (infoから)
    info = fetch_fundamental_data(ticker_symbol)
    currency = "JPY" # デフォルト
    # info取得時に yf.Ticker(ticker_symbol).info を呼んでいるが、キャッシュされていないので効率は悪いが簡略化のため再取得
    try:
        ticker_obj = yf.Ticker(ticker_symbol)
        currency = ticker_obj.info.get("currency", "JPY")
    except:
        pass
        
    unit_label = "億円" if currency == "JPY" else f"100万 {currency}"
    divisor = 100000000 if currency == "JPY" else 1000000
    
    if financial_stats:
        result_lines.append(f"- **対象決算期**: {financial_stats.get('決算期', 'N/A')} (通貨: {currency})")
        for key, value in financial_stats.items():
            if key == "決算期": continue
            if value is not None and not pd.isna(value):
                # 見やすくフォーマット
                formatted_value = value / divisor
                result_lines.append(f"- **{key}**: {formatted_value:,.1f} {unit_label}")
    else:
        result_lines.append("- 財務情報(CF/BS/PL)は取得できませんでした。")
        
    # 4. 適時開示情報 (TDnet) の取得
    result_lines.append("\n## 最新の適時開示 (TDnet)")
    disclosures = fetch_recent_disclosures(ticker_symbol, limit=5)
    if disclosures:
        for item in disclosures:
            result_lines.append(f"- **{item['time']}**: [{item['title']}]({item['url']})")
    else:
        result_lines.append("- 直近の適時開示情報は見つかりませんでした。")
        
    return "\n".join(result_lines)

def main():
    import io
    import sys
    # Windows console encoding fix
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    
    # テストとして、トヨタ自動車とAppleの銘柄を分析
    tickers = ["7203.T", "AAPL"]
    
    for ticker in tickers:
        print(f"\n{'='*60}")
        print(f"[{ticker}] の分析を開始します")
        print(f"{'='*60}")
        
        # 1. ファンダメンタル分析
        print("\n--- ファンダメンタル指標 ---")
        fundamentals = fetch_fundamental_data(ticker)
        for key, value in fundamentals.items():
            if value == "N/A" or value is None:
                print(f"{key}: N/A")
            elif isinstance(value, float):
                if "時価総額" in key:
                    print(f"{key}: {value:,.0f}")
                else:
                    print(f"{key}: {value:.2f}")
            else:
                print(f"{key}: {value}")
                
        # 2. テクニカル分析
        print("\n--- テクニカル分析 ---")
        print("過去1年のデータを取得し、RSI, MACD, 移動平均, ボリンジャーバンドを計算中...")
        
        # 内部でanalyze_stock_as_textの戻り値が変わったためテストは手動で行う
        text_result = analyze_stock_as_text(ticker)
        print(text_result)
        
        # 以降は関数内で出力されるため不要になります
        
if __name__ == "__main__":
    main()
