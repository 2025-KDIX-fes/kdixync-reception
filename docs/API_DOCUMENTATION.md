# KDIXync API Documentation

## 概要

KDIXyncは、イベント会場での来場者グループ管理、ゲームスコア記録、待ち行列管理、会場入退場管理、リアルタイム分析機能を提供するRESTful APIです。

## 基本情報

- **API Version**: 1.0.0
- **Base URL**: `https://kdixync-prod.workers.dev/api/v1`
- **Protocol**: HTTPS
- **Data Format**: JSON
- **Authentication**: API Key (Header: `X-API-Key`)

## 認証

すべての保護されたエンドポイントは、APIキーによる認証が必要です。

```http
X-API-Key: egm_live_1234567890abcdef
```

### APIキーの種類

| クライアントタイプ | 説明 | 権限 |
|---|---|---|
| `GAME_CLIENT` | ゲームクライアント | ゲームスコア記録 |
| `STAFF_RECORD` | スタッフ記録端末 | 手動スコア記録 |
| `MOBILE_APP` | モバイルアプリ | グループ情報閲覧 |
| `ENTRANCE_RECEPTION` | 入場受付 | グループ登録・管理 |
| `VENUE_RECEPTION` | 会場受付 | 入退場管理 |
| `CHECKOUT` | 退場処理 | 退場・成績表示 |
| `WAITING_DISPLAY` | 待ち表示 | 待ち状況表示 |
| `DASHBOARD_ADMIN` | 管理ダッシュボード | 全機能アクセス |

## エラーハンドリング

APIは統一されたエラーレスポンス形式を使用します：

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

### 主要なエラーコード

| コード | 説明 | HTTPステータス |
|---|---|---|
| `VALIDATION_ERROR` | リクエストデータの検証エラー | 400 |
| `UNAUTHORIZED` | 認証が必要 | 401 |
| `FORBIDDEN` | アクセス権限なし | 403 |
| `GROUP_NOT_FOUND` | グループが見つからない | 404 |
| `SCORE_NOT_FOUND` | スコアが見つからない | 404 |
| `INTERNAL_SERVER_ERROR` | サーバー内部エラー | 500 |

## レスポンス形式

成功時のレスポンスは以下の形式です：

```json
{
  "success": true,
  "data": { ... }
}
```

ページネーション対応エンドポイントの場合：

```json
{
  "success": true,
  "data": [...],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 100,
    "totalPages": 5
  }
}
```

## 主要なエンドポイント

### 1. グループ管理

#### グループ登録
```http
POST /api/v1/groups
Content-Type: application/json
X-API-Key: your-api-key

{
  "group_name": "田中グループ",
  "member_count": 4
}
```

#### グループ一覧取得
```http
GET /api/v1/groups?page=1&limit=20&status=waiting
X-API-Key: your-api-key
```

#### NFCカード紐付け
```http
POST /api/v1/groups/{id}/assign-card
Content-Type: application/json
X-API-Key: your-api-key

{
  "nfc_card_idm": "0123456789ABCDEF"
}
```

#### NFCカードからグループ取得
```http
GET /api/v1/groups/nfc/{nfc_card_idm}
X-API-Key: your-api-key
```

#### ゲームプレイ状況確認（新規）
```http
GET /api/v1/groups/nfc/{nfc_card_idm}/game-status
X-API-Key: your-api-key
```

#### グループのスキップ
```http
POST /api/v1/groups/{id}/skip
X-API-Key: your-api-key
```

呼び出し済み（called）のグループが来場しない場合にスキップします。

#### グループのキャンセル
```http
POST /api/v1/groups/{id}/cancel
X-API-Key: your-api-key
```

待機中（waiting）または呼び出し済み（called）のグループをキャンセルします。

#### スキップグループの復活
```http
POST /api/v1/groups/{id}/restore
X-API-Key: your-api-key
```

スキップ済み（skipped）のグループを呼び出し済み（called）状態に復活させます。

### 2. ゲーム管理

#### スコア記録
```http
POST /api/v1/games/CodeHunter/scores
Content-Type: application/json
X-API-Key: your-api-key

{
  "group_id": "01234567-89ab-cdef-0123-456789abcdef",
  "score": 3,
  "metadata": {
    "difficulty": "hard",
    "time_taken": 180
  }
}
```

#### ランキング取得
```http
GET /api/v1/games/CodeHunter/ranking
X-API-Key: your-api-key
```

#### グループ別スコア取得
```http
GET /api/v1/groups/{id}/scores
X-API-Key: your-api-key
```

### 3. 待ち行列管理

#### 次の番号呼び出し
```http
PUT /api/v1/queue/call-next
X-API-Key: your-api-key
```

#### 現在呼び出し中のグループ取得
```http
GET /api/v1/queue/calling
X-API-Key: your-api-key
```

レスポンス例：
```json
{
  "success": true,
  "data": {
    "current_calling_number": 7,
    "main_called_group": {
      "group_id": "...",
      "queue_number": 7,
      "group_name": "田中グループ"
    },
    "priority_called_groups": [
      {
        "group_id": "...",
        "queue_number": 5,
        "group_name": "佐藤グループ"
      }
    ]
  }
}
```

現在呼び出し中のメイングループと、復活した優先グループ（番号が前のcalled状態のグループ）を取得します。

#### 待ち状況取得
```http
GET /api/v1/groups/{id}/wait-info
X-API-Key: your-api-key
```

#### グループ進捗取得
```http
GET /api/v1/groups/{id}/progress
X-API-Key: your-api-key
```

### 4. 会場管理

#### 入場処理
```http
POST /api/v1/venue/enter
Content-Type: application/json
X-API-Key: your-api-key

{
  "group_id": "01234567-89ab-cdef-0123-456789abcdef"
}
```

#### 会場状況取得
```http
GET /api/v1/venue/occupancy
X-API-Key: your-api-key
```

### 5. 分析・統計

#### リアルタイム統計
```http
GET /api/v1/analytics/realtime
X-API-Key: your-api-key
```

## データモデル

### VisitorGroup（来場者グループ）

```json
{
  "group_id": "01234567-89ab-cdef-0123-456789abcdef",
  "nfc_card_idm": "0123456789ABCDEF",
  "group_name": "田中グループ",
  "member_count": 4,
  "queue_number": 1001,
  "status": "waiting",
  "codehunter_played": true,
  "bugsweeper_played": false,
  "classroomfinder_played": true,
  "datahunting_played": false,
  "nazotokirush_played": false,
  "registered_at": "2024-01-01T10:00:00.000Z",
  "updated_at": "2024-01-01T10:30:00.000Z"
}
```

#### ステータス一覧
- `registered`: 登録済み
- `waiting`: 待機中
- `called`: 呼び出し済み
- `entered`: 入場済み
- `completed`: 完了
- `skipped`: スキップ済み（呼び出したが来場せず）
- `canceled`: キャンセル済み

#### ゲームプレイ状況
- `codehunter_played`: CodeHunterゲームのプレイ状況（boolean）
- `bugsweeper_played`: BugSweeperゲームのプレイ状況（boolean）
- `classroomfinder_played`: ClassroomFinderゲームのプレイ状況（boolean）
- `datahunting_played`: DataHuntingゲームのプレイ状況（boolean）
- `nazotokirush_played`: NazotokiRushゲームのプレイ状況（boolean）

### GameScore（ゲームスコア）

```json
{
  "id": "score_123456789",
  "group_id": "01234567-89ab-cdef-0123-456789abcdef",
  "game_type": "CodeHunter",
  "score": 3,
  "played_at": "2024-01-01T12:00:00.000Z",
  "metadata": {
    "difficulty": "hard",
    "time_taken": 180
  }
}
```

#### ゲームタイプ
- `CodeHunter`: コードハンター
- `BugSweeper`: バグスイーパー
- `ClassroomFinder`: 教室ファインダー
- `DataHunting`: データハンティング
- `NazotokiRush`: 謎解きラッシュ

#### スコア範囲
- 0-4の整数値（4が最高スコア）

## レート制限

APIには以下のレート制限が適用されます：

- **一般エンドポイント**: 1000リクエスト/時間
- **リアルタイム統計**: 60リクエスト/分
- **管理者エンドポイント**: 100リクエスト/分

制限に達した場合、HTTP 429 Too Many Requestsが返されます。

## ヘルスチェック

システムの健康状態を確認するためのエンドポイントが提供されています：

```http
GET /api/v1/health
```

レスポンス例：
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "timestamp": "2024-01-01T12:00:00.000Z",
    "version": "1.0.0",
    "services": {
      "database": {
        "status": "healthy",
        "latency_ms": 12
      },
      "api": {
        "status": "healthy",
        "response_time_ms": 45
      }
    }
  }
}
```

## Prometheus メトリクス

監視用のPrometheusメトリクスが以下のエンドポイントで提供されます：

```http
GET /api/v1/health/metrics
GET /api/v1/analytics/metrics
```

### 主要メトリクス

- `event_api_visitor_groups_total`: 総グループ数
- `event_api_venue_current_occupancy`: 現在の会場人数
- `event_api_game_plays_total`: ゲームプレイ総数
- `event_api_database_latency_ms`: データベースレイテンシ

## SDKとツール

### cURL例

```bash
# グループ登録
curl -X POST https://api.example.com/api/v1/groups \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"group_name": "テストグループ", "member_count": 2}'

# スコア記録
curl -X POST https://api.example.com/api/v1/games/CodeHunter/scores \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"group_id": "group-id", "score": 4}'
```

### JavaScript例

```javascript
const API_BASE = 'https://api.example.com/api/v1';
const API_KEY = 'your-api-key';

// グループ登録
async function createGroup(groupName, memberCount) {
  const response = await fetch(`${API_BASE}/groups`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': API_KEY
    },
    body: JSON.stringify({
      group_name: groupName,
      member_count: memberCount
    })
  });
  
  return await response.json();
}

// スコア記録
async function recordScore(gameType, groupId, score) {
  const response = await fetch(`${API_BASE}/games/${gameType}/scores`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Key': API_KEY
    },
    body: JSON.stringify({
      group_id: groupId,
      score: score
    })
  });
  
  return await response.json();
}
```

## 開発環境

### テスト環境

```bash
# テスト実行
npm test

# APIベースURL
https://kdixync-dev.workers.dev/api/v1
```

## 変更履歴

### v1.1.0 (2025-10-22)
- グループ状態管理の拡張
  - `skipped`状態を追加（呼び出し無応答グループ）
  - `canceled`状態を追加（キャンセルグループ）
- 新しいエンドポイント
  - `POST /api/v1/groups/{id}/skip` - グループをスキップ
  - `POST /api/v1/groups/{id}/cancel` - グループをキャンセル
  - `POST /api/v1/groups/{id}/restore` - スキップグループを復活
  - `GET /api/v1/queue/calling` - 現在呼び出し中の全グループ取得
- 複数グループの同時呼び出し対応
- 優先グループ（復活グループ）の可視化

### v1.0.0 (2024-01-01)
- 初回リリース
- 基本的なCRUD操作
- 認証・認可機能
- リアルタイム統計
- Prometheusメトリクス