# Cloudflare 地理的制限設定ガイド

## 1. Cloudflare Workers での実装 (推奨)

### 利点
- コード内で柔軟な制御が可能
- 特定のエンドポイントのみ制限可能
- カスタムエラーメッセージ
- 無料で利用可能

### 実装済み機能
- 日本 (JP) 以外からのアクセスをブロック
- ヘルスチェックエンドポイントは除外
- **開発環境・本番環境問わず厳密に制限を適用**
- 地理情報が取得できない場合も厳格にブロック
- 詳細なログ出力とアクセス状況の可視化

## 2. Cloudflare Dashboard での設定

### 2.1 WAF (Web Application Firewall) ルール

1. **Cloudflare Dashboard** にログイン
2. **Security** > **WAF** > **Custom rules** に移動
3. **Create rule** をクリック

#### ルール設定例:
```
Rule name: Block Non-Japan Traffic
Field: Country
Operator: does not equal
Value: Japan
Action: Block
```

### 2.2 IP Access Rules

1. **Security** > **WAF** > **Tools** に移動
2. **IP Access Rules** セクション
3. 特定のIPアドレスを許可/ブロック

#### 設定例:
```
IP Address: 0.0.0.0/0 (全世界)
Action: Block
Notes: Block all except Japan

IP Address: [日本のIPレンジ]
Action: Allow
Notes: Allow Japan traffic
```

### 2.3 Firewall Rules (従来の方法)

1. **Security** > **WAF** > **Firewall rules** に移動
2. **Create a Firewall rule** をクリック

#### ルール例:
```
Rule name: Japan Only Access
Expression: (ip.geoip.country ne "JP")
Action: Block
```

## 3. 設定の比較

| 方法 | 費用 | 柔軟性 | 設定難易度 | 推奨度 |
|------|------|--------|------------|--------|
| Workers内実装 | 無料 | 高 | 中 | ⭐⭐⭐⭐⭐ |
| WAF Custom Rules | 有料 | 中 | 低 | ⭐⭐⭐ |
| IP Access Rules | 無料 | 低 | 低 | ⭐⭐ |
| Firewall Rules | 有料 | 中 | 低 | ⭐⭐⭐ |

## 4. 現在の実装詳細

### 4.1 地理的制限ミドルウェア
- **ファイル**: `src/middleware/geo-restriction.ts`
- **機能**: CF-IPCountry ヘッダーを使用して国を判定
- **除外パス**: `/api/v1/health`, `/api/v1/metrics`

### 4.2 設定可能なオプション

#### 環境変数での制御
```bash
# 地理的制限を無効化 (緊急時のみ)
echo "false" | npx wrangler secret put GEO_RESTRICTION_ENABLED --env production
echo "false" | npx wrangler secret put GEO_RESTRICTION_ENABLED --env development

# 許可国の設定 (デフォルト: 日本のみ)
echo '["JP"]' | npx wrangler secret put ALLOWED_COUNTRIES --env production
echo '["JP", "US"]' | npx wrangler secret put ALLOWED_COUNTRIES --env production  # 複数国許可の例
```

#### 許可国の追加
```typescript
// 複数国を許可する場合
const allowedCountries = ['JP', 'US', 'KR'];
if (!allowedCountries.includes(country)) {
  // ブロック処理
}
```

## 5. テスト方法

### 5.1 VPN を使用したテスト
1. VPN で日本以外の国に接続
2. API エンドポイントにアクセス
3. 403 エラーが返されることを確認

### 5.2 curl でのテスト
```bash
# 正常なアクセス (日本から)
curl https://kdix-fes-backend-api-prod.elnathkm.workers.dev/api/v1/groups

# ヘッダーを偽装してテスト
curl -H "CF-IPCountry: US" https://kdix-fes-backend-api-prod.elnathkm.workers.dev/api/v1/groups
```

## 6. 監視とログ

### 6.1 ブロックされたアクセスの監視
```bash
# Wrangler でログを確認
npx wrangler tail --env production --format pretty
```

### 6.2 アラート設定
- Cloudflare Analytics でブロック数を監視
- 異常なアクセス数の場合はアラート

## 7. 緊急時の対応

### 7.1 制限の一時無効化（緊急時のみ）
```bash
# 本番環境で制限を無効化
echo "false" | npx wrangler secret put GEO_RESTRICTION_ENABLED --env production

# 開発環境で制限を無効化
echo "false" | npx wrangler secret put GEO_RESTRICTION_ENABLED --env development

# 制限を再有効化
echo "true" | npx wrangler secret put GEO_RESTRICTION_ENABLED --env production
```

### 7.2 特定IPの緊急許可
```typescript
// コード内で特定IPを許可
const emergencyAllowedIPs = ['xxx.xxx.xxx.xxx'];
if (emergencyAllowedIPs.includes(clientIP)) {
  return next();
}
```

## 8. 注意事項

### 8.1 制限事項
- CDN/プロキシ経由のアクセスは正確な地理情報が取得できない場合がある
- VPN使用者は制限を回避可能
- 日本国内でも海外のVPN経由だとブロックされる

### 8.2 開発時の注意事項
- **開発環境でも地理的制限が有効**なため、日本国外からの開発は制限される
- VPN等で日本のIPアドレスを使用するか、`GEO_RESTRICTION_ENABLED=false`で一時的に無効化
- ローカル開発時（`wrangler dev`）はCloudflareのヘッダーが利用できないため制限が適用されない場合がある

### 8.3 法的考慮事項
- 地理的制限は完全ではないことを理解
- 必要に応じて利用規約に明記
- データ保護法への準拠を確認