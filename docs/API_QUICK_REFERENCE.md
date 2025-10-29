# 🚀 KDIXync API クイックリファレンス

## 📋 概要

KDIXync APIの開発者向けクイックリファレンスです。実際の実装に基づいた正確なエンドポイント情報を提供します。

## 🔗 基本情報

- **Base URL**: `https://kdixync-prod.workers.dev/api/v1`
- **認証**: JWT Bearer Token または APIキー
- **Content-Type**: `application/json`
- **レスポンス形式**: 統一されたJSON形式

## 🔐 認証

### JWT認証（スタッフアプリ用）
```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### APIキー認証（システム端末用）
```http
X-API-Key: kdxf_k7m9x2q8w5e1r4t6y3u8i9o0
```

## 📊 レスポンス形式

### 成功レスポンス
```json
{
  "success": true,
  "data": { ... }
}
```

### エラーレスポンス
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "エラーメッセージ",
    "timestamp": "2024-01-01T00:00:00.000Z",
    "requestId": "req_123456789"
  }
}
```

## 👥 グループ管理

### グループ登録
```http
POST /api/v1/groups
Content-Type: application/json
Authorization: Bearer <token>

{
  "group_name": "田中グループ",
  "member_count": 4
}
```

### グループ一覧取得
```http
GET /api/v1/groups?page=1&limit=20&status=waiting&search=田中
Authorization: Bearer <token>
```

### グループ情報取得
```http
GET /api/v1/groups/{group_id}
Authorization: Bearer <token>
```

### グループ情報更新
```http
PUT /api/v1/groups/{group_id}
Content-Type: application/json
Authorization: Bearer <token>

{
  "group_name": "田中グループ（更新）",
  "member_count": 3,
  "status": "called"
}
```

**ステータス値:** `registered`, `waiting`, `called`, `entered`, `completed`, `skipped`, `canceled`

### グループのスキップ
```http
POST /api/v1/groups/{group_id}/skip
Authorization: Bearer <token>
```

呼び出し済み（called）のグループが来場しない場合にスキップ。

### グループのキャンセル
```http
POST /api/v1/groups/{group_id}/cancel
Authorization: Bearer <token>
```

待機中（waiting）または呼び出し済み（called）のグループをキャンセル。

### スキップグループの復活
```http
POST /api/v1/groups/{group_id}/restore
Authorization: Bearer <token>
```

スキップ済み（skipped）のグループを呼び出し済み（called）状態に復活。

### NFCカード紐付け
```http
POST /api/v1/groups/{group_id}/assign-card
Content-Type: application/json
Authorization: Bearer <token>

{
  "nfc_card_idm": "0123456789ABCDEF"
}
```

## 🎮 ゲーム管理

### スコア記録
```http
POST /api/v1/games/{gameType}/scores
Content-Type: application/json
Authorization: Bearer <token>

{
  "group_id": "01234567-89ab-cdef-0123-456789abcdef",
  "score": 3,
  "metadata": {
    "difficulty": "hard",
    "time_taken": 180
  }
}
```

**ゲームタイプ:**
- `CodeHunter`: コードハンター
- `BugSweeper`: バグスイーパー
- `ClassroomFinder`: 教室ファインダー
- `DataHunting`: データハンティング
- `NazotokiRush`: 謎解きラッシュ

**スコア範囲:** 0-4 (4が最高スコア)

## 🚶 待ち行列管理

### 現在の呼び出し状況取得
```http
GET /api/v1/queue/status
Authorization: Bearer <token>
```

### 現在呼び出し中のグループ取得
```http
GET /api/v1/queue/calling
Authorization: Bearer <token>
```

**レスポンス例:**
```json
{
  "success": true,
  "data": {
    "current_calling_number": 7,
    "main_called_group": { ... },
    "priority_called_groups": [ ... ]
  }
}
```

現在呼び出し中のメイングループと、復活した優先グループを取得。

### 次の番号呼び出し
```http
PUT /api/v1/queue/call-next
Authorization: Bearer <token>
```

### 手動呼び出し
```http
POST /api/v1/queue/manual-call
Content-Type: application/json
Authorization: Bearer <token>

{
  "queue_number": 1010
}
```

## 🏢 会場管理

### 現在の人数状況取得
```http
GET /api/v1/venue/occupancy
Authorization: Bearer <token>
```

### 入場処理
```http
POST /api/v1/venue/enter
Content-Type: application/json
Authorization: Bearer <token>

{
  "group_id": "01234567-89ab-cdef-0123-456789abcdef"
}
```

### 退場処理
```http
POST /api/v1/venue/exit
Content-Type: application/json
Authorization: Bearer <token>

{
  "group_id": "01234567-89ab-cdef-0123-456789abcdef"
}
```

## 📊 分析・統計

### リアルタイム統計
```http
GET /api/v1/analytics/realtime
Authorization: Bearer <token>
```

## 🏥 ヘルスチェック

### システムヘルスチェック
```http
GET /api/v1/health
```

## 🚨 エラーコード一覧

| コード | 説明 | HTTPステータス |
|--------|------|----------------|
| `VALIDATION_ERROR` | リクエストデータの検証エラー | 400 |
| `UNAUTHORIZED` | 認証が必要 | 401 |
| `FORBIDDEN` | アクセス権限なし | 403 |
| `GROUP_NOT_FOUND` | グループが見つからない | 404 |
| `SCORE_NOT_FOUND` | スコアが見つからない | 404 |
| `RATE_LIMIT_EXCEEDED` | レート制限超過 | 429 |
| `INTERNAL_SERVER_ERROR` | サーバー内部エラー | 500 |

## 🔄 レート制限

- **一般エンドポイント**: 100リクエスト/分
- **リアルタイム統計**: 60リクエスト/分
- **管理者エンドポイント**: 100リクエスト/分

## 📱 モバイルアプリ対応

KDIX fes APIはReact Native/Expoモバイルアプリに対応しています。

## 📞 サポート

- **ドキュメント**: [OpenAPI仕様書](./openapi.yaml)
- **プロジェクト**: KDIX fes API
- **Supabase**: https://xhbqfhpxtsrpcikukkyd.supabase.co

---

**作成日**: 2024年12月8日  
**更新日**: 2024年12月8日  
**バージョン**: 1.0.0