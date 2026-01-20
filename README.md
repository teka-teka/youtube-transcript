# YouTube Transcript App

YouTube動画のトランスクリプト（字幕）を取得するアプリケーションです。

## 必要な環境

- Python 3.12以上
- Node.js 18以上
- Poetry (Pythonパッケージマネージャー)

## セットアップ手順

### 1. バックエンドのセットアップ

```bash
cd backend
poetry install
```

### 2. フロントエンドのセットアップ

```bash
cd frontend
npm install
```

### 3. 環境変数の設定

フロントエンドの `.env` ファイルを編集して、ローカルのバックエンドURLを設定します：

```bash
cd frontend
echo "VITE_API_URL=http://localhost:8000" > .env
```

## 実行方法

### バックエンドの起動

```bash
cd backend
poetry run fastapi dev app/main.py --port 8000
```

バックエンドは http://localhost:8000 で起動します。

### フロントエンドの起動

別のターミナルで：

```bash
cd frontend
npm run dev
```

フロントエンドは http://localhost:5173 で起動します。

## 使い方

1. ブラウザで http://localhost:5173 を開きます
2. YouTube動画のURLを入力します（例: https://www.youtube.com/watch?v=xxxxx）
3. 「取得」ボタンをクリックします
4. トランスクリプトが表示されます

## 機能

- YouTube動画のトランスクリプト取得
- 複数言語対応（利用可能な言語を選択可能）
- タイムスタンプ表示/非表示の切り替え
- クリップボードへのコピー機能

## 注意事項

- このアプリはローカル環境での実行を推奨します
- クラウド環境（AWS、GCP、Azureなど）ではYouTubeのIP制限により動作しない場合があります
