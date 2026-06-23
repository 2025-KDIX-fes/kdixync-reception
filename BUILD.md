# MacOSアプリケーションのビルド手順

このドキュメントでは、KDIXync Registration ConsoleをMacOS用のスタンドアロンアプリケーション(.app)としてビルドする方法を説明します。

## 前提条件

- macOS 10.13以降
- Python 3.10以上
- pip (Pythonパッケージマネージャー)

## 準備

### 1. 依存関係のインストール

通常の実行用依存関係とビルド用依存関係をインストールします。

```bash
# 実行用依存関係
pip install -r requirements.txt

# ビルド用依存関係
pip install -r requirements-build.txt
```

**注意**: `pyscard`ライブラリには PC/SC スマートカードドライバが必要です。macOSでは標準で組み込まれています。

## ビルド方法

### 方法1: ビルドスクリプトを使用(推奨)

```bash
./build_macos.sh
```

このスクリプトは以下を自動的に実行します:
- PyInstallerのインストール確認
- 以前のビルド成果物のクリーンアップ
- .appバンドルのビルド
- ビルド結果の確認

### 方法2: PyInstallerを直接使用

```bash
pyinstaller KDIXync.spec
```

## ビルド成果物

ビルドが成功すると、以下のディレクトリに.appバンドルが生成されます:

```
dist/KDIXync.app
```

## アプリケーションの実行

```bash
open dist/KDIXync.app
```

または、Finderから`dist/KDIXync.app`をダブルクリックして起動できます。

## 配布用DMGの作成(オプション)

配布しやすくするため、DMGイメージを作成できます:

```bash
hdiutil create -volname KDIXync \
  -srcfolder dist/KDIXync.app \
  -ov -format UDZO \
  KDIXync.dmg
```

これにより、`KDIXync.dmg`ファイルが生成されます。

## トラブルシューティング

### ビルドエラー: モジュールが見つからない

特定のモジュールが見つからない場合、[KDIXync.spec](KDIXync.spec)の`hiddenimports`リストに追加してください。

```python
hiddenimports=[
    'PySide6.QtCore',
    # ... 既存のインポート ...
    'your_missing_module',  # ここに追加
],
```

### アプリが起動しない

ターミナルから直接実行してエラーメッセージを確認してください:

```bash
./dist/KDIXync.app/Contents/MacOS/KDIXync
```

### NFCリーダーが動作しない

- macOSにはPC/SCドライバが組み込まれていますが、NFCリーダーが接続されていることを確認してください
- システム設定でアプリにUSBデバイスへのアクセス許可が必要な場合があります

## ビルド設定のカスタマイズ

[KDIXync.spec](KDIXync.spec)ファイルで以下をカスタマイズできます:

- **アプリアイコン**: `icon=None`を`icon='path/to/icon.icns'`に変更
- **バンドルID**: `bundle_identifier='com.kdixync.reception'`を変更
- **バージョン**: `version='1.0.0'`を更新
- **追加ファイル**: `datas`リストにファイルやディレクトリを追加

### アイコンの追加例

.pngファイルを.icnsに変換:

```bash
# icon.pngを準備
mkdir icon.iconset
sips -z 16 16     icon.png --out icon.iconset/icon_16x16.png
sips -z 32 32     icon.png --out icon.iconset/icon_16x16@2x.png
sips -z 32 32     icon.png --out icon.iconset/icon_32x32.png
sips -z 64 64     icon.png --out icon.iconset/icon_32x32@2x.png
sips -z 128 128   icon.png --out icon.iconset/icon_128x128.png
sips -z 256 256   icon.png --out icon.iconset/icon_128x128@2x.png
sips -z 256 256   icon.png --out icon.iconset/icon_256x256.png
sips -z 512 512   icon.png --out icon.iconset/icon_256x256@2x.png
sips -z 512 512   icon.png --out icon.iconset/icon_512x512.png
sips -z 1024 1024 icon.png --out icon.iconset/icon_512x512@2x.png
iconutil -c icns icon.iconset
```

その後、`KDIXync.spec`を更新:

```python
app = BUNDLE(
    coll,
    name='KDIXync.app',
    icon='icon.icns',  # ここを変更
    # ...
)
```

## コード署名とノータリゼーション(本番配布用)

App Storeの外で配布する場合、Appleの開発者証明書で署名とノータリゼーションが必要です:

1. Apple Developer Programに登録
2. 開発者証明書を取得
3. ビルド後に署名:

```bash
codesign --deep --force --verify --verbose \
  --sign "Developer ID Application: Your Name" \
  dist/KDIXync.app
```

4. ノータリゼーションを申請:

```bash
xcrun notarytool submit KDIXync.dmg \
  --apple-id your@email.com \
  --team-id TEAM_ID \
  --wait
```

詳細は[Appleの公式ドキュメント](https://developer.apple.com/documentation/security/notarizing_macos_software_before_distribution)を参照してください。

## 参考リンク

- [PyInstaller公式ドキュメント](https://pyinstaller.org/en/stable/)
- [PySide6ドキュメント](https://doc.qt.io/qtforpython-6/)
- [Appleコード署名ガイド](https://developer.apple.com/documentation/security/notarizing_macos_software_before_distribution)
