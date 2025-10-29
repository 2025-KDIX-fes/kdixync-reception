# 📱 KDIX fes スタッフアプリ用 Supabase Auth 実装ガイド

## 📋 概要

このドキュメントは、KDIX fes APIのスタッフクライアントアプリケーション向けのSupabase Auth実装方法を説明します。JWT認証を使用したセキュアなスタッフ認証システムの構築手順を提供します。

## 🎯 対象アプリケーション

- **スタッフモバイルアプリ** (React Native / Expo)

## 🔧 Supabase プロジェクト設定

### 1. 認証設定

#### Supabase Dashboard での設定
```
1. Supabase Dashboard にログイン
2. プロジェクト選択 (xhbqfhpxtsrpcikukkyd)
3. Authentication > Settings
4. 以下を設定:
   - Site URL: com.kdixync.staffapp://
   - Redirect URLs: com.kdixync.staffapp://auth/callback
   - Email Auth: 有効
   - Email confirmations: 有効（推奨）
   - Secure email change: 有効
```

#### 環境変数設定
```bash
# React Native / Expo用
SUPABASE_URL=https://xhbqfhpxtsrpcikukkyd.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
API_BASE_URL=https://kdixync-prod.kdix.com/api/v1
```

### 2. データベーススキーマ

#### スタッフプロファイルテーブル
- `staff_profiles` テーブルが必要
- `id`, `staff_id`, `display_name`, `role`, `department`, `permissions`, `active` フィールド
- ロール: `staff`, `manager`, `admin`

#### Row Level Security (RLS)
- スタッフは自分のプロファイルのみ閲覧可能
- 管理者は全プロファイル閲覧可能
- APIサーバーはService Role Keyでアクセス

## 💻 React Native 実装

### パッケージインストール
```bash
npm install @supabase/supabase-js
npm install react-native-url-polyfill
npm install @react-native-async-storage/async-storage
```

### 基本設定
```typescript
// lib/supabase.ts
import 'react-native-url-polyfill/auto'
import AsyncStorage from '@react-native-async-storage/async-storage'
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = 'https://xhbqfhpxtsrpcikukkyd.supabase.co'
const supabaseAnonKey = 'your-anon-key'

export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    storage: AsyncStorage,
    autoRefreshToken: true,
    persistSession: true,
    detectSessionInUrl: false,
  },
})
```

## 🔐 認証フロー

### スタッフアプリの認証フロー
1. スタッフがメール/パスワードでログイン
2. Supabase AuthがJWTトークンを発行
3. アプリがAPIリクエスト時にBearerトークンを送信
4. APIサーバーがトークンを検証
5. スタッフプロファイルから権限を取得
6. 権限チェック後にAPIレスポンスを返却

## 📊 権限システム

### JWT権限（スタッフ用）
| ロール | 権限 | 説明 |
|--------|------|------|
| `staff` | `groups:read`, `groups:update`, `scores:read`, `queue:read`, `venue:read` | 一般スタッフ |
| `manager` | `groups:all`, `scores:read`, `queue:all`, `venue:all`, `analytics:read` | 管理者 |
| `admin` | `*` | システム管理者（全権限） |

### 権限の詳細説明
| 権限 | 説明 | 対象エンドポイント |
|------|------|-------------------|
| `groups:create` | グループ登録 | `POST /api/v1/groups` |
| `groups:read` | グループ情報閲覧 | `GET /api/v1/groups/*` |
| `groups:update` | グループ情報更新 | `PUT /api/v1/groups/*` |
| `groups:assign_card` | NFCカード紐付け | `POST /api/v1/groups/*/assign-card` |
| `scores:create` | スコア記録 | `POST /api/v1/games/*/scores` |
| `scores:read` | スコア閲覧 | `GET /api/v1/games/*/scores` |
| `queue:read` | 待ち状況閲覧 | `GET /api/v1/queue/status` |
| `queue:all` | 待ち行列管理 | `/api/v1/queue/*` |
| `venue:read` | 会場状況閲覧 | `GET /api/v1/venue/occupancy` |
| `venue:all` | 会場管理 | `/api/v1/venue/*` |
| `analytics:read` | 分析データ閲覧 | `GET /api/v1/analytics/*` |
| `*` | 全権限 | 全エンドポイント |

## 🔧 トラブルシューティング

### よくある問題と解決方法

#### 1. セッションが保持されない
- AsyncStorageの設定を確認
- autoRefreshTokenとpersistSessionを有効にする

#### 2. プロファイル取得エラー
- RLSポリシーの確認
- スタッフが自分のプロファイルを読み取れるか確認

#### 3. トークン期限切れ
- 自動リフレッシュの実装
- onAuthStateChangeでTOKEN_REFRESHEDイベントを監視

## 📚 参考資料

- [Supabase Auth Documentation](https://supabase.com/docs/guides/auth)
- [React Native Supabase](https://supabase.com/docs/guides/getting-started/tutorials/with-react-native)
- [Row Level Security](https://supabase.com/docs/guides/auth/row-level-security)

---

**作成日**: 2024年12月8日  
**更新日**: 2024年12月8日  
**バージョン**: 1.0.0