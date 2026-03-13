import io
import sys
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from stock_analyzer import analyze_stock_as_text

# Windowsコンソールでの文字化け対策（ログ用）
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

app = FastAPI(
    title="Stock Analysis API",
    description="株価のファンダメンタル、テクニカル、財務状況、適時開示情報を分析して返すAPI",
    version="1.0.0"
)

# CORSの設定（Difyやブラウザからの直接呼び出しを許可）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalysisResponse(BaseModel):
    ticker: str
    analysis: str

@app.get("/", tags=["Root"])
def read_root():
    return {"message": "Stock Analysis API is running. Use /analyze?ticker=7203.T to get analysis."}

@app.get("/analyze", response_model=AnalysisResponse, tags=["Analysis"])
def analyze_stock_get(ticker: str = Query(..., description="銘柄コード（日本株は .T を付ける、例: 7203.T）")):
    """
    指定された銘柄コードの分析を実行し、結果をMarkdown形式のテキストとして返します。
    """
    try:
        result_text = analyze_stock_as_text(ticker)
        return AnalysisResponse(ticker=ticker, analysis=result_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析中にエラーが発生しました: {str(e)}")

@app.post("/analyze", response_model=AnalysisResponse, tags=["Analysis"])
def analyze_stock_post(ticker_data: dict):
    """
    POSTリクエスト経由での分析実行。JSONボディで {'ticker': '7203.T'} のように指定します。
    """
    ticker = ticker_data.get("ticker")
    if not ticker:
        raise HTTPException(status_code=400, detail="tickerを指定してください")
    
    try:
        result_text = analyze_stock_as_text(ticker)
        return AnalysisResponse(ticker=ticker, analysis=result_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析中にエラーが発生しました: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    # ポート 8001 で起動（MCPサーバーの 8000 と競合しないように）
    print("株価分析APIを起動しています... (http://localhost:8001)")
    uvicorn.run(app, host="0.0.0.0", port=8001)
