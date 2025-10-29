# グループ状態管理ガイド

## 概要

このガイドでは、KDIXync APIのグループ状態管理機能について説明します。特に、呼び出しに応答しないグループ（スキップ機能）とキャンセル処理の運用方法を解説します。

## グループの状態遷移

### 基本的な状態フロー

```
registered/waiting → called → entered → completed
```

1. **registered/waiting**: グループ登録・待機中
2. **called**: キューシステムが呼び出し
3. **entered**: 会場に入場
4. **completed**: チェックアウト完了（カード返却）

### 例外的な状態

#### スキップ（skipped）
呼び出したが来場しなかった場合の状態。後で復活可能。

```
waiting → called → skipped → (復活) → called
```

#### キャンセル（canceled）
グループが自主的にキャンセルした場合の状態。

```
waiting → canceled
called → canceled
```

## 状態一覧

| 状態 | 日本語 | 説明 | 次に遷移可能な状態 |
|------|--------|------|-------------------|
| `registered` | 登録済み | グループが登録された状態 | `waiting`, `called`, `canceled` |
| `waiting` | 待機中 | 待ち行列で待機中 | `called`, `canceled` |
| `called` | 呼び出し済み | 呼び出されました | `entered`, `skipped`, `canceled` |
| `entered` | 入場済み | 会場に入場済み | `completed` |
| `completed` | 完了 | 体験完了・退場済み | - |
| `skipped` | スキップ済み | 呼び出したが来場せず | `called` (復活) |
| `canceled` | キャンセル済み | キャンセルされた | - |

## API使用方法

### 1. グループをスキップ

呼び出し済み（`called`）のグループが一定時間経過しても来場しない場合、スキップします。

```http
POST /api/v1/groups/{group_id}/skip
Authorization: Bearer <token>
```

**条件**: グループが`called`状態であること

**レスポンス例**:
```json
{
  "success": true,
  "data": {
    "message": "Group skipped successfully",
    "group": {
      "group_id": "01234567-89ab-cdef-0123-456789abcdef",
      "group_name": "田中グループ",
      "status": "skipped",
      "queue_number": 1005
    }
  }
}
```

**エラー例**:
```json
{
  "success": false,
  "error": {
    "code": "SKIP_FAILED",
    "message": "Only called groups can be skipped"
  }
}
```

---

### 2. グループをキャンセル

待機中（`waiting`）または呼び出し済み（`called`）のグループをキャンセルします。

```http
POST /api/v1/groups/{group_id}/cancel
Authorization: Bearer <token>
```

**条件**: グループが`waiting`または`called`状態であること

**レスポンス例**:
```json
{
  "success": true,
  "data": {
    "message": "Group canceled successfully",
    "group": {
      "group_id": "01234567-89ab-cdef-0123-456789abcdef",
      "group_name": "佐藤グループ",
      "status": "canceled",
      "queue_number": 1003
    }
  }
}
```

---

### 3. スキップグループを復活

スキップ済み（`skipped`）のグループを呼び出し済み（`called`）状態に復活させます。

```http
POST /api/v1/groups/{group_id}/restore
Authorization: Bearer <token>
```

**条件**: グループが`skipped`状態であること

**レスポンス例**:
```json
{
  "success": true,
  "data": {
    "message": "Group restored successfully",
    "group": {
      "group_id": "01234567-89ab-cdef-0123-456789abcdef",
      "group_name": "田中グループ",
      "status": "called",
      "queue_number": 1005
    }
  }
}
```

---

### 4. 現在呼び出し中のグループ取得

現在呼び出し中のメイングループと、復活した優先グループを取得します。

```http
GET /api/v1/queue/calling
Authorization: Bearer <token>
```

**レスポンス例**:
```json
{
  "success": true,
  "data": {
    "current_calling_number": 1007,
    "main_called_group": {
      "group_id": "...",
      "queue_number": 1007,
      "group_name": "田中グループ",
      "member_count": 4,
      "status": "called"
    },
    "priority_called_groups": [
      {
        "group_id": "...",
        "queue_number": 1005,
        "group_name": "佐藤グループ",
        "member_count": 2,
        "status": "called"
      },
      {
        "group_id": "...",
        "queue_number": 1006,
        "group_name": "鈴木グループ",
        "member_count": 3,
        "status": "called"
      }
    ]
  }
}
```

**フィールド説明**:
- `current_calling_number`: 現在の呼び出し番号
- `main_called_group`: メインで呼び出されているグループ（`current_calling_number`に該当）
- `priority_called_groups`: 復活した優先グループ（番号が`current_calling_number`より小さい`called`状態のグループ）

---

## 運用シナリオ

### シナリオ1: 呼び出しても来場しない場合

1. **グループA（1005番）を呼び出し**
   ```http
   PUT /api/v1/queue/call-next
   ```
   → グループA: `called`状態

2. **5分経過しても来場せず**

3. **グループAをスキップ**
   ```http
   POST /api/v1/groups/{groupA_id}/skip
   ```
   → グループA: `skipped`状態

4. **次のグループB（1006番）を呼び出し**
   ```http
   PUT /api/v1/queue/call-next
   ```
   → グループB: `called`状態
   → `current_calling_number` = 1006

5. **グループAが到着**

6. **グループAを復活**
   ```http
   POST /api/v1/groups/{groupA_id}/restore
   ```
   → グループA: `called`状態（優先グループとして）

7. **呼び出し状況を確認**
   ```http
   GET /api/v1/queue/calling
   ```
   レスポンス:
   ```json
   {
     "current_calling_number": 1006,
     "main_called_group": { "queue_number": 1006, ... },
     "priority_called_groups": [
       { "queue_number": 1005, ... }  // グループA
     ]
   }
   ```

8. **どちらのグループも入場可能**
   - グループAが先に来た場合: `POST /api/v1/venue/enter` (groupA_id)
   - グループBが先に来た場合: `POST /api/v1/venue/enter` (groupB_id)

---

### シナリオ2: キャンセル申し出

1. **グループC（1010番）が待機中**
   → グループC: `waiting`状態

2. **グループCが受付でキャンセル申し出**

3. **グループCをキャンセル**
   ```http
   POST /api/v1/groups/{groupC_id}/cancel
   ```
   → グループC: `canceled`状態

4. **結果**
   - グループCは待機列から除外
   - 統計データには「キャンセル」として記録される
   - 次のグループが繰り上がる

---

### シナリオ3: 複数グループの同時呼び出し

1. **グループD（1012番）とグループE（1013番）を呼び出し**
   → 両方とも`called`状態

2. **グループDが来ない→スキップ**
   ```http
   POST /api/v1/groups/{groupD_id}/skip
   ```

3. **次のグループF（1014番）を呼び出し**
   ```http
   PUT /api/v1/queue/call-next
   ```
   → `current_calling_number` = 1014

4. **グループDが到着→復活**
   ```http
   POST /api/v1/groups/{groupD_id}/restore
   ```

5. **現在の呼び出し状況**
   ```http
   GET /api/v1/queue/calling
   ```
   レスポンス:
   ```json
   {
     "current_calling_number": 1014,
     "main_called_group": { "queue_number": 1014 },  // グループF
     "priority_called_groups": [
       { "queue_number": 1012 },  // グループD（復活）
       { "queue_number": 1013 }   // グループE（元から呼び出し中）
     ]
   }
   ```

---

## 呼び出し番号表示システムでの活用

### 表示画面の実装例

```jsx
import { useEffect, useState } from 'react';

function CallingDisplay() {
  const [calling, setCalling] = useState(null);

  useEffect(() => {
    const fetchCalling = async () => {
      const response = await fetch('/api/v1/queue/calling', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setCalling(data.data);
      }
    };

    fetchCalling();
    const interval = setInterval(fetchCalling, 5000); // 5秒ごとに更新
    return () => clearInterval(interval);
  }, []);

  if (!calling) return <div>読み込み中...</div>;

  return (
    <div className="calling-display">
      <h1>現在呼び出し中</h1>
      
      {/* メイングループ */}
      <div className="main-group">
        <div className="number">{calling.current_calling_number}番</div>
        {calling.main_called_group && (
          <div className="name">{calling.main_called_group.group_name} 様</div>
        )}
      </div>

      {/* 優先グループ（復活したグループ） */}
      {calling.priority_called_groups.length > 0 && (
        <div className="priority-groups">
          <h2>優先呼び出し中</h2>
          {calling.priority_called_groups.map(group => (
            <div key={group.group_id} className="priority-group">
              <span className="number">{group.queue_number}番</span>
              <span className="name">{group.group_name} 様</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
```

### 表示イメージ

```
━━━━━━━━━━━━━━━━━━
  現在呼び出し中
━━━━━━━━━━━━━━━━━━
    1014番
  山田グループ 様
    
  優先呼び出し中
    1012番 佐藤グループ 様
    1013番 鈴木グループ 様
━━━━━━━━━━━━━━━━━━
```

これにより、復活したグループも明示的に表示され、来場者が混乱することなく案内できます。

---

## ベストプラクティス

### スキップのタイミング
- **推奨**: 呼び出しから3-5分経過後
- 混雑状況に応じて調整
- スタッフ判断で柔軟に対応

### 復活の運用
- スキップされたグループが到着したら即座に復活
- 復活後は優先的に案内
- 複数の優先グループがある場合、番号の若い順に案内

### キャンセルの記録
- キャンセル理由をメモとして記録（将来の改善に活用）
- 統計データでキャンセル率を追跡
- ピーク時のキャンセル対策を検討

---

## エラーハンドリング

### よくあるエラー

#### 1. 状態が不正
```json
{
  "error": {
    "code": "SKIP_FAILED",
    "message": "Only called groups can be skipped"
  }
}
```

**対処**: グループの現在の状態を確認し、適切な操作を行う

#### 2. グループが見つからない
```json
{
  "error": {
    "code": "GROUP_NOT_FOUND",
    "message": "Group not found"
  }
}
```

**対処**: グループIDが正しいか確認

---

## 統計とモニタリング

### 追跡すべき指標

1. **スキップ率**: スキップされたグループ / 総呼び出しグループ
2. **復活率**: 復活したグループ / スキップされたグループ
3. **キャンセル率**: キャンセルされたグループ / 総登録グループ
4. **平均スキップ時間**: 呼び出しからスキップまでの平均時間

### 分析例

```sql
-- スキップ率の計算
SELECT 
  COUNT(*) FILTER (WHERE status = 'skipped') AS skipped_count,
  COUNT(*) FILTER (WHERE status = 'called') AS called_count,
  (COUNT(*) FILTER (WHERE status = 'skipped')::float / 
   COUNT(*) FILTER (WHERE status IN ('called', 'skipped', 'entered')) * 100) AS skip_rate_percent
FROM visitor_groups
WHERE registered_at >= CURRENT_DATE;
```

---

## サポート

ご質問やお問い合わせは KDIX.Fes 2025 運営チームまで。

**関連ドキュメント**:
- [API Documentation](./API_DOCUMENTATION.md)
- [API Quick Reference](./API_QUICK_REFERENCE.md)
- [Public Wait Status API](./PUBLIC_WAIT_STATUS_API.md)

