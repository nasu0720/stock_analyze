# Stock Analysis Tool (MCP & FastAPI)

このプロジェクトは、日本株および米国株の分析（ファンダメンタル、テクニカル、財務状況、適時開示情報）を行い、Markdown形式のレポートおよびチャート画像を生成するツールです。
MCP（Model Context Protocol）サーバーとしての動作に加え、スタンドアロンの FastAPI サーバーとしても利用可能です。

## 主な機能

- **ファンダメンタル指標**: 時価総額、PER、PBR、ROE、ROA、事業概要（yfainance利用）
- **テクニカル分析**: SMA, RSI, MACD, ボリンジャーバンド等の計算とチャート画像生成
- **財務・キャッシュフロー**: 営業CF、フリーCF、総資産、売上高等（単位の自動調整機能付き）
- **適時開示情報 (TDnet)**: 株探をスクレイピングして直近の開示情報を取得（日本株のみ）

## セットアップ

### 必要条件
- Python 3.10以上

### 依存ライブラリのインストール
```bash
pip install -r requirements.txt
```

## 使い方

### 1. MCP サーバー (Dify等との連携用)
デフォルトでポート **8000** で稼働します。
```bash
python mcp_server.py
```

### 2. スタンドアロン API (REST API)
デフォルトでポート **8001** で稼働します。
```bash
python stock_api.py
```
- エンドポイント: `GET /analyze?ticker=7203.T` もしくは `POST /analyze` (JSON指定)

### 3. スクリプトとして直接実行
```bash
python stock_analyzer.py
```
※ `main()` 内で指定された銘柄の分析が実行され、Markdownファイルと画像が生成されます。

## 免責事項
このツールは投資勧誘を目的としたものではありません。投資に関する最終決定はご自身の判断で行ってください。
