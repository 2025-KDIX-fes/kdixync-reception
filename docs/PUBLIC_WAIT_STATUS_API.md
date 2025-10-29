# 来場者向け待ち時間確認API

## 概要

来場者がスマートフォンで自分のグループの待ち時間を確認するためのパブリックAPIです。
認証不要でアクセスでき、QRコードを使った簡単なアクセスが可能です。

## エンドポイント一覧

### 1. 現在の呼び出し番号取得

現在呼び出されている番号のみを取得します。待ち表示ディスプレイなどに使用できます。

```http
GET /api/v1/public/wait-status
```

#### リクエスト例

```bash
curl https://kdixync-prod.workers.dev/api/v1/public/wait-status
```

```javascript
const response = await fetch('https://kdixync-prod.workers.dev/api/v1/public/wait-status');
const data = await response.json();
console.log(`現在の呼び出し番号: ${data.data.current_calling}`);
```

#### レスポンス例

**成功時 (200 OK)**
```json
{
  "success": true,
  "data": {
    "current_calling": 1003
  }
}
```

**エラー時 (500 Internal Server Error)**
```json
{
  "success": false,
  "error": {
    "code": "QUEUE_STATUS_FETCH_FAILED",
    "message": "Failed to fetch current calling number",
    "timestamp": "2025-10-15T12:00:00.000Z"
  }
}
```

---

### 2. グループ別待ち情報取得

特定のグループの詳細な待ち時間情報を取得します。来場者向けスマートフォンサイトで使用します。

```http
GET /api/v1/public/wait-status/:group_id
```

#### パラメータ

| パラメータ | 型 | 必須 | 説明 |
|----------|---|------|------|
| `group_id` | string (UUID) | ✓ | グループID（QRコードに含まれる） |

#### リクエスト例

```bash
curl https://kdixync-prod.workers.dev/api/v1/public/wait-status/550e8400-e29b-41d4-a716-446655440000
```

```javascript
const groupId = '550e8400-e29b-41d4-a716-446655440000';
const response = await fetch(
  `https://kdixync-prod.workers.dev/api/v1/public/wait-status/${groupId}`
);
const data = await response.json();

if (data.success) {
  console.log(`グループ名: ${data.data.group_name}`);
  console.log(`あなたの番号: ${data.data.your_number}`);
  console.log(`現在呼び出し中: ${data.data.current_calling}`);
  console.log(`待ち組数: ${data.data.queue_position}`);
  console.log(`推定待ち時間: ${data.data.estimated_wait_minutes}分`);
  console.log(`ステータス: ${data.data.status_display}`);
}
```

#### レスポンス例

**成功時 (200 OK)**
```json
{
  "success": true,
  "data": {
    "group_name": "田中グループ",
    "your_number": 1005,
    "current_calling": 1003,
    "queue_position": 2,
    "estimated_wait_minutes": 10,
    "status": "waiting",
    "status_display": "待機中"
  }
}
```

**グループが見つからない場合 (404 Not Found)**
```json
{
  "success": false,
  "error": {
    "code": "GROUP_NOT_FOUND",
    "message": "Group not found",
    "timestamp": "2025-10-15T12:00:00.000Z"
  }
}
```

**サーバーエラー (500 Internal Server Error)**
```json
{
  "success": false,
  "error": {
    "code": "WAIT_STATUS_FETCH_FAILED",
    "message": "Failed to fetch wait status",
    "timestamp": "2025-10-15T12:00:00.000Z"
  }
}
```

---

## レスポンスフィールド詳細

### グループ別待ち情報

| フィールド | 型 | 説明 |
|----------|---|------|
| `group_name` | string | グループ名 |
| `your_number` | number | あなたの待ち番号 |
| `current_calling` | number | 現在呼び出されている番号 |
| `queue_position` | number | 前に何組待っているか（0 = 次はあなた） |
| `estimated_wait_minutes` | number | 推定待ち時間（分）※ |
| `status` | string | ステータス（英語）`waiting`, `called`, `entered`, `completed` など |
| `status_display` | string | ステータス（日本語表示用） |

※ 推定待ち時間は過去の平均体験時間から計算されます。オープン直後など入場者がいない場合は `0` になります。

### ステータス一覧

| status | status_display | 説明 |
|--------|---------------|------|
| `registered` | 登録済み | グループが登録された状態 |
| `waiting` | 待機中 | 待ち行列で待機中 |
| `called` | 呼び出し済み | 呼び出されました。受付にお越しください |
| `entered` | 入場済み | 会場に入場済み |
| `completed` | 完了 | 体験完了・退場済み |
| `skipped` | スキップ済み | 呼び出されたが来場しなかった（復活可能） |
| `canceled` | キャンセル済み | グループがキャンセルした |
| `exited` | 退場済み | 退場処理完了 |

---

## 認証

これらのエンドポイントは**認証不要**です。

## セキュリティ

- グループIDはUUID（36文字のランダム文字列）で推測は実質不可能
- QRコードはスタッフ画面からのみ来場者に提供され、露出が限定的
- 表示される情報は個人を特定できない（グループ名、待ち番号、待ち時間のみ）

## 使用例

### 来場者向けWebサイト（React）

```jsx
import { useEffect, useState } from 'react';

function WaitStatusPage({ groupId }) {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const response = await fetch(
          `https://kdixync-prod.workers.dev/api/v1/public/wait-status/${groupId}`
        );
        const data = await response.json();
        
        if (data.success) {
          setStatus(data.data);
        } else {
          setError(data.error.message);
        }
      } catch (err) {
        setError('データの取得に失敗しました');
      } finally {
        setLoading(false);
      }
    };

    fetchStatus();
    // 30秒ごとに自動更新
    const interval = setInterval(fetchStatus, 30000);
    return () => clearInterval(interval);
  }, [groupId]);

  if (loading) return <div>読み込み中...</div>;
  if (error) return <div>エラー: {error}</div>;

  return (
    <div className="wait-status">
      <h1>{status.group_name} 様</h1>
      <div className="status-card">
        <p className="status">{status.status_display}</p>
        <div className="numbers">
          <div>
            <span className="label">あなたの番号</span>
            <span className="number">{status.your_number}</span>
          </div>
          <div>
            <span className="label">現在呼び出し中</span>
            <span className="number">{status.current_calling}</span>
          </div>
        </div>
        <div className="wait-info">
          <p>待ち組数: {status.queue_position}組</p>
          <p>推定待ち時間: 約{status.estimated_wait_minutes}分</p>
        </div>
      </div>
    </div>
  );
}

export default WaitStatusPage;
```

### 待ち表示ディスプレイ（Vue）

```vue
<template>
  <div class="display">
    <h1>現在の呼び出し番号</h1>
    <div class="current-number">{{ currentCalling }}</div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      currentCalling: '---',
    };
  },
  mounted() {
    this.fetchCurrentNumber();
    setInterval(this.fetchCurrentNumber, 5000); // 5秒ごとに更新
  },
  methods: {
    async fetchCurrentNumber() {
      try {
        const response = await fetch(
          'https://kdixync-prod.workers.dev/api/v1/public/wait-status'
        );
        const data = await response.json();
        if (data.success) {
          this.currentCalling = data.data.current_calling;
        }
      } catch (error) {
        console.error('Failed to fetch current number:', error);
      }
    },
  },
};
</script>
```

---

## QRコード運用フロー

1. **受付時**: スタッフがグループを登録
2. **QRコード表示**: スタッフ画面にQRコードが表示される
3. **撮影**: 来場者がスマートフォンでQRコードを撮影
4. **サイトアクセス**: QRコードから待ち時間確認サイトにアクセス
5. **リアルタイム確認**: 自分の順番や待ち時間をリアルタイムで確認

### QRコードのURL形式

```
https://your-waiting-site.com/wait/550e8400-e29b-41d4-a716-446655440000
```

フロントエンドでgroup_idを抽出し、APIを呼び出します。

---

## レート制限

推奨設定:
- 同一IPから **1分間に30リクエスト** まで
- 通常の来場者利用では十分な制限値

---

## エラーハンドリング

### クライアント側でのエラーハンドリング例

```javascript
async function getWaitStatus(groupId) {
  try {
    const response = await fetch(
      `https://kdixync-prod.workers.dev/api/v1/public/wait-status/${groupId}`
    );
    const data = await response.json();

    if (!data.success) {
      // APIがエラーを返した場合
      switch (data.error.code) {
        case 'GROUP_NOT_FOUND':
          return { error: 'グループが見つかりませんでした。受付にお問い合わせください。' };
        case 'WAIT_STATUS_FETCH_FAILED':
          return { error: '待ち時間の取得に失敗しました。しばらく待ってから再度お試しください。' };
        default:
          return { error: 'エラーが発生しました。' };
      }
    }

    return { data: data.data };
  } catch (error) {
    // ネットワークエラーなど
    return { error: 'ネットワークエラーが発生しました。インターネット接続を確認してください。' };
  }
}
```

---

## サポート

ご質問やお問い合わせは KDIX.Fes 2025 運営チームまで。
https://kdixfes.com

