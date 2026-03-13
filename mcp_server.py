import sys
# 標準出力の文字化け（cp932エラー）対策として、sys.stdoutをutf-8に強制する
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from stock_analyzer import analyze_stock_as_text

# FastMCPサーバーの初期化
# Docker等の外部ネットワークからの通信(異なるHostヘッダー)を許可するためセキュリティ設定を変更
mcp = FastMCP(
    "Stock Analyzer Server",
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False)
)

@mcp.tool()
def analyze_stock(ticker: str) -> str:
    """
    指定したティッカーシンボル（銘柄コード）の株価データと財務情報を取得し、
    ファンダメンタル指標とテクニカル指標の分析結果を返します。
    日本株の場合は '.T' を付けてください（例: 7203.T, 9984.T）。
    米国株の場合はそのまま指定してください（例: AAPL, TSLA）。
    """
    try:
        result = analyze_stock_as_text(ticker)
        return result
    except Exception as e:
        return f"エラーが発生しました: {str(e)}"

if __name__ == "__main__":
    import uvicorn
    # Dify Docker 等からネットワーク経由でアクセスするため、SSE トランスポートで起動
    # hostを "0.0.0.0" にすることで外部(Dockerコンテナ等)からのアクセスを許可します
    print("MCPサーバーを SSE モードで起動しています... (http://0.0.0.0:8000)")
    
    # FastMCPのStarlette/FastAPIアプリ(sse_app)を取得してuvicornで起動する
    # hostを0.0.0.0に明示することで、Dockerからの通信(host.docker.internal)を受け付けます
    try:
        app = mcp.sse_app
        uvicorn.run(app, host="0.0.0.0", port=8000)
    except Exception as e:
        print(f"起動エラー: {e}")
