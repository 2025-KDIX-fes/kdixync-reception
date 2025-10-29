# KDIXync Registration Console

イベント来場者グループ管理アプリケーション（Python + PySide6）

## 概要

KDIXync APIと連携して、イベントのグループを状態別に管理し、NFCカードの紐付けやスキップ/復活などの操作を行うデスクトップアプリケーションです。

## 主要機能

- **グループ一覧表示**: 状態別（registered/waiting/called/entered/completed）でタブ切り替え表示
- **検索**: グループ名または呼び出し番号での検索
- **詳細表示**: 選択したグループの詳細情報とゲームプレイ状況を右ペインに表示
- **NFCカード紐付け**: グループとNFCカードの関連付け
- **スキップ/復活**: called状態のグループをスキップ、skipped状態のグループを復活
- **ページング**: 一覧のページ切り替え（前へ/次へ）
- **自動更新**: 30秒ごとに自動でデータをリロード
- **設定画面**: APIキーとベースURLをGUIから設定可能

## セットアップ

### 必要環境

- Python 3.10以上
- pip

### インストール

1. リポジトリをクローン

```bash
git clone https://github.com/your-repo/kdixync-registration.git
cd kdixync-registration
```

2. 依存関係をインストール

```bash
pip install -r requirements.txt
```

### 設定

初回起動時、またはメニューバーの「設定 > API設定」から以下を設定してください：

- **APIベースURL**: 例 `https://kdixync-prod.workers.dev/api/v1`
- **APIキー**: KDIXync APIのAPIキー

設定は `~/.kdixync_config.json` に保存されます。

環境変数でも設定可能です（GUI設定が優先）：

```bash
export KDIXYNC_API_BASE=https://kdixync-prod.workers.dev/api/v1
export KDIXYNC_API_KEY=your-api-key-here
```

## 実行

```bash
python main.py
```

または

```bash
python -m src.ui_main
```

## 使い方

### 基本操作

1. **状態タブ切り替え**: 上部のタブをクリックして状態別にグループを表示
2. **検索**: 検索ボックスにキーワードを入力し、Enterまたは「再読込」をクリック
   - 検索対象は右のドロップダウンで「名前」または「番号」を選択
3. **行選択**: テーブルの行をクリックすると右側に詳細が表示されます
4. **ページング**: 下部の「前へ」「次へ」でページを切り替え

### アクション

- **NFCカードの紐付け**: 右下のボタンをクリック→カードIDmを入力→確認ダイアログでYes
- **スキップ**: called状態の行を選択時のみ活性化、クリックで確認後実行
- **復活**: skipped状態の行を選択時のみ活性化、クリックで確認後実行

### 自動更新

- アプリは30秒ごとに自動で現在のタブのデータを再取得します
- 手動更新したい場合は「再読込」ボタンをクリック

## プロジェクト構成

```
kdixync-registration/
├── main.py                 # エントリーポイント
├── requirements.txt        # 依存関係
├── README.md              # このファイル
├── src/
│   ├── __init__.py
│   ├── models.py          # pydanticモデル
│   ├── api.py             # APIクライアント
│   ├── config.py          # 設定管理
│   └── ui_main.py         # メインウィンドウとUI
└── docs/                   # APIドキュメント等
```

## 開発

### 依存ライブラリ

- **PySide6**: Qt6ベースのGUIフレームワーク
- **httpx**: 高速HTTPクライアント
- **pydantic**: データバリデーション
- **python-dotenv**: 環境変数管理
- **qasync**: Qt非同期サポート（将来用）

### API連携

KDIXync APIの以下のエンドポイントを使用：

- `GET /api/v1/groups` - グループ一覧取得
- `GET /api/v1/groups/{id}` - グループ詳細取得
- `PUT /api/v1/groups/{id}` - グループ情報更新
- `POST /api/v1/groups/{id}/assign-card` - NFCカード紐付け
- `GET /api/v1/groups/nfc/{nfc_card_idm}` - NFCカードからグループ検索
- `POST /api/v1/groups/{id}/skip` - グループスキップ
- `POST /api/v1/groups/{id}/restore` - グループ復活

詳細は `docs/API_DOCUMENTATION.md` および `docs/openapi.yaml` を参照してください。

## ライセンス

(ライセンス情報を記載してください)

## 貢献

プルリクエストや issue は歓迎します。

## サポート

問題が発生した場合は issue を作成するか、開発者に連絡してください。


