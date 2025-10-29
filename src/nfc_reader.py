"""
NFCリーダー管理モジュール
ACR122U等のUSB接続NFCリーダーでカードを読み取る
macOS対応: PC/SC (pyscard) を使用
"""
import threading
import time
from typing import Callable, Optional


class NFCReader:
    """NFCカード読み取りクラス"""

    def __init__(self):
        """NFCリーダーを初期化"""
        self.is_running = False
        self.reader_thread = None
        self.on_card_detected = None
        self.reader = None
        self.connection = None
        self.last_card_uid = None
        self.last_read_time = 0
        self.read_cooldown = 3  # 同じカードの再読み取り防止（秒）

    def initialize(self):
        """
        NFCリーダーデバイスを初期化
        macOSではPC/SC経由でACR122Uに接続

        Returns:
            bool: 初期化成功したらTrue
        """
        try:
            from smartcard.System import readers
            from smartcard.util import toHexString

            # 利用可能なリーダーを取得
            available_readers = readers()

            if not available_readers:
                print("NFCリーダーが見つかりません")
                self.reader = None
                return False

            # 最初のリーダーを使用（通常ACR122U）
            self.reader = available_readers[0]
            print(f"NFCリーダーを検出: {self.reader}")
            return True

        except Exception as e:
            print(f"NFCリーダーの初期化に失敗: {e}")
            # デバッグモード: リーダーがなくても動作可能
            self.reader = None
            return False

    def start_reading(self, callback: Callable[[str], None]):
        """
        カード読み取りを開始

        Args:
            callback: カード検出時に呼ばれるコールバック関数（引数: card_uid）
        """
        if self.is_running:
            print("既に読み取り中です")
            return

        self.on_card_detected = callback
        self.is_running = True
        self.reader_thread = threading.Thread(target=self._reading_loop, daemon=True)
        self.reader_thread.start()
        print("NFC読み取りを開始しました")

    def stop_reading(self):
        """カード読み取りを停止"""
        print("NFC読み取りを停止中...")
        self.is_running = False

        # 接続を切断してブロッキングを解除
        if self.connection:
            try:
                self.connection.disconnect()
                self.connection = None
            except:
                pass

        # デーモンスレッドなので強制的にjoinしない（アプリ終了時に自動終了）
        # タイムアウト付きで短時間だけ待機
        if self.reader_thread and self.reader_thread.is_alive():
            self.reader_thread.join(timeout=0.5)

        print("NFC読み取りを停止しました")

    def _reading_loop(self):
        """カード読み取りループ（別スレッドで実行）"""
        from smartcard.Exceptions import NoCardException, CardConnectionException
        from smartcard.util import toHexString

        # ACR122U LEDとブザー制御コマンド
        LED_OFF = [0xFF, 0x00, 0x40, 0x00, 0x04, 0x00, 0x00, 0x00, 0x00]
        BUZZER_OFF = [0xFF, 0x00, 0x52, 0x00]

        # PN53x ダイレクトコマンド (FF 00 00 00 [len] [PN53x command])
        # InListPassiveTarget: D4 4A [MaxTg] [BrTy] [InitiatorData...]
        # MaxTg: 最大ターゲット数 (01)
        # BrTy: 通信速度とタイプ (00 = ISO14443A 106kbps)
        INLIST_PASSIVE_TARGET = [0xFF, 0x00, 0x00, 0x00, 0x04, 0xD4, 0x4A, 0x01, 0x00]

        def get_response(connection, length):
            """GET RESPONSEコマンドで追加データを取得"""
            GET_RESPONSE = [0xFF, 0xC0, 0x00, 0x00, length]
            return connection.transmit(GET_RESPONSE)

        while self.is_running:
            try:
                if not self.is_running:
                    break

                if self.reader:
                    # リーダーに接続
                    self.connection = self.reader.createConnection()
                    self.connection.connect()

                    # 初期設定: LED/ブザーOFF
                    try:
                        self.connection.transmit(LED_OFF)
                        self.connection.transmit(BUZZER_OFF)
                    except:
                        pass

                    if not self.is_running:
                        break

                    # ISO14443A カードを検出
                    data, sw1, sw2 = self.connection.transmit(INLIST_PASSIVE_TARGET)

                    # SW=61XX の場合、GET RESPONSEで追加データを取得
                    if sw1 == 0x61:
                        # sw2 = 残りのバイト数
                        data, sw1, sw2 = get_response(self.connection, sw2)

                    # 成功レスポンス: 0x9000
                    if sw1 == 0x90 and sw2 == 0x00 and len(data) >= 2:
                        # レスポンス形式: D5 4B [NbTg] [TargetData...]
                        # D5 4B: InListPassiveTargetレスポンス
                        # NbTg: 検出されたターゲット数

                        if data[0] == 0xD5 and data[1] == 0x4B and len(data) > 2:
                            nb_targets = data[2]

                            if nb_targets > 0:
                                # ターゲット検出成功
                                # レスポンス形式: D5 4B [NbTg] [Tg] [SENS_RES(2)] [SEL_RES(1)] [NFCID_Len] [NFCID...]
                                # インデックス:    0  1    2     3    4-5          6           7           8...

                                if len(data) >= 8:
                                    nfcid_len = data[7]  # NFCIDの長さ (インデックス7)

                                    if len(data) >= 8 + nfcid_len:
                                        # UIDを抽出 (インデックス8から)
                                        uid_bytes = data[8:8+nfcid_len]
                                        card_uid = ''.join([f'{b:02X}' for b in uid_bytes])

                                        print(f"カード検出: UID={card_uid}")
                                        self._handle_card_detected(card_uid)

                                        # 同じカードの再読み取り防止のため、短時間待機
                                        # クールダウン機構で制御されるため、ここでは待機しない
                                        # カードが置かれたままでもクールダウン期間（3秒）後に次の読み取りが可能

                    # ポーリング間隔
                    time.sleep(0.3)

                    if self.connection:
                        try:
                            self.connection.disconnect()
                        except:
                            pass
                        self.connection = None

                else:
                    # デバッグモード: リーダーなし
                    time.sleep(0.5)

            except NoCardException:
                # カードなし - 通常の状態
                if self.connection:
                    try:
                        self.connection.disconnect()
                    except:
                        pass
                    self.connection = None
                time.sleep(0.3)
            except CardConnectionException:
                # 接続エラー - リトライ
                if self.connection:
                    try:
                        self.connection.disconnect()
                    except:
                        pass
                    self.connection = None
                time.sleep(0.5)
            except Exception as e:
                # その他のエラー - ログ出力してループ継続
                if self.is_running:  # 終了処理中のエラーは無視
                    print(f"カード読み取りエラー: {e}")
                if self.connection:
                    try:
                        self.connection.disconnect()
                    except:
                        pass
                    self.connection = None
                time.sleep(0.5)

        # ループ終了時のクリーンアップ
        if self.connection:
            try:
                self.connection.disconnect()
            except:
                pass
            self.connection = None
        print("NFCリーダーループ終了")

    def _handle_card_detected(self, card_uid: str):
        """
        カード検出時の処理

        Args:
            card_uid: 検出したカードのUID
        """
        current_time = time.time()

        # 同じカードの連続読み取りを防止
        if (card_uid == self.last_card_uid and
                current_time - self.last_read_time < self.read_cooldown):
            print(f"[NFC DEBUG] クールダウン中: {card_uid} (残り{self.read_cooldown - (current_time - self.last_read_time):.1f}秒)")
            return

        self.last_card_uid = card_uid
        self.last_read_time = current_time

        # コールバック関数を呼び出し
        if self.on_card_detected:
            self.on_card_detected(card_uid)

    def reset_cooldown(self):
        """クールダウンをリセット（エラー時などに即座に別のカードを受け付け可能にする）"""
        print(f"[NFC DEBUG] クールダウンをリセット")
        self.last_card_uid = None
        self.last_read_time = 0

    def simulate_card_read(self, card_uid: str):
        """
        カード読み取りをシミュレート（テスト用）

        Args:
            card_uid: シミュレートするカードUID
        """
        self._handle_card_detected(card_uid)

    def close(self):
        """リーダーを閉じる"""
        self.stop_reading()
        if self.connection:
            try:
                self.connection.disconnect()
            except:
                pass
