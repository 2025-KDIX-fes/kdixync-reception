from __future__ import annotations
from typing import List, Any, Optional
from PySide6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QTabWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTableView, QLabel, QSplitter, QComboBox,
    QMessageBox, QFormLayout, QDialog, QDialogButtonBox, QCheckBox
)
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QTimer, QSortFilterProxyModel, QObject, Signal

from .api import KdiXyncApiClient
from .config import load_config, save_config
from .nfc_reader import NFCReader


class GroupsTableModel(QAbstractTableModel):
    headers = [
        "group_name", "member_count", "queue_number", "status",
        "nfc_card_idm", "registered_at", "updated_at",
    ]

    def __init__(self, rows: List[dict[str, Any]] | None = None) -> None:
        super().__init__()
        self._rows = rows or []

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return len(self._rows)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return len(self.headers)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid():
            return None
        if role in (Qt.DisplayRole, Qt.EditRole):
            row = self._rows[index.row()]
            key = self.headers[index.column()]
            return str(row.get(key, ""))
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return self.headers[section]
        return section + 1

    def setRows(self, rows: List[dict[str, Any]]):
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()

    def row(self, row_index: int) -> dict[str, Any]:
        return self._rows[row_index]

    def sort(self, column: int, order: Qt.SortOrder = Qt.AscendingOrder):
        """列でソート"""
        self.layoutAboutToBeChanged.emit()
        key = self.headers[column]
        reverse = (order == Qt.DescendingOrder)
        
        # ソートキーの型を推測して適切にソート
        def sort_key(row):
            val = row.get(key)
            # 数値として扱える場合は数値でソート
            if isinstance(val, (int, float)):
                return val
            # 文字列の場合
            if isinstance(val, str):
                # 数値文字列なら数値に変換
                try:
                    return int(val)
                except (ValueError, TypeError):
                    pass
                try:
                    return float(val)
                except (ValueError, TypeError):
                    pass
            return str(val)
        
        self._rows.sort(key=sort_key, reverse=reverse)
        self.layoutChanged.emit()


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("設定")
        self.resize(500, 250)

        layout = QFormLayout(self)
        self.input_base_url = QLineEdit()
        self.input_api_key = QLineEdit()
        self.input_api_key.setEchoMode(QLineEdit.Password)

        # NFC自動入力オプション
        self.chk_nfc_enabled = QCheckBox("NFCカード自動読み取りを有効化")
        self.chk_nfc_enabled.setToolTip("NFCリーダーでカードをタッチすると自動的にIDが入力されます")

        layout.addRow("APIベースURL", self.input_base_url)
        layout.addRow("APIキー", self.input_api_key)
        layout.addRow("", self.chk_nfc_enabled)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def set_values(self, base_url: str, api_key: str, nfc_enabled: bool):
        self.input_base_url.setText(base_url)
        self.input_api_key.setText(api_key)
        self.chk_nfc_enabled.setChecked(nfc_enabled)

    def get_values(self):
        return (
            self.input_base_url.text().strip(),
            self.input_api_key.text().strip(),
            self.chk_nfc_enabled.isChecked()
        )


class MainWindow(QMainWindow):
    STATUSES = ["registered", "waiting", "called", "entered", "completed"]
    LOCATIONS = {
        "lobby": "ロビー",
        "E101": "E101 入り口"
    }

    # NFCカード検出用のシグナル
    nfc_card_detected = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.resize(1200, 800)

        self.config = load_config()
        self.api = KdiXyncApiClient(
            base_url=self.config.get("api_base_url", ""),
            api_key=self.config.get("api_key", "")
        )
        self.current_location: str = self.config.get("location", "E101")

        # NFCリーダー初期化
        self.nfc_reader = NFCReader()
        self.nfc_enabled = self.config.get("nfc_enabled", False)
        self.nfc_dialog_open = False  # NFCダイアログが開いているか
        
        # ウィンドウタイトルに場所を表示
        loc_name = self.LOCATIONS.get(self.current_location, self.current_location)
        self.setWindowTitle(f"KDIXync Registration Console - {loc_name}")
        
        self.current_status: str = "waiting"
        self.current_rows: List[dict[str, Any]] = []
        self.current_page: int = 1
        self.page_limit: int = 50
        self.total_pages: int = 1

        # Menu bar
        menubar = self.menuBar()
        settings_menu = menubar.addMenu("設定")
        settings_action = settings_menu.addAction("API設定")
        settings_action.triggered.connect(self._open_settings)
        
        # 場所選択メニュー
        location_menu = menubar.addMenu("場所")
        self.location_actions = {}
        for loc_id, loc_name in self.LOCATIONS.items():
            action = location_menu.addAction(loc_name)
            action.setCheckable(True)
            action.setChecked(loc_id == self.current_location)
            action.triggered.connect(lambda checked, lid=loc_id: self._change_location(lid))
            self.location_actions[loc_id] = action

        # Top search bar (統合)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("検索キーワードを入力（名前/番号）")
        self.search_target = QComboBox()
        self.search_target.addItems(["名前", "番号"])  # 名前=API search、番号=client-side filter
        self.reload_btn = QPushButton("再読込")

        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("検索:"))
        top_bar.addWidget(self.search_box)
        top_bar.addWidget(self.search_target)
        top_bar.addWidget(self.reload_btn)

        # Pagination controls
        self.lbl_page_info = QLabel("ページ: 1 / 1")
        self.btn_prev = QPushButton("前へ")
        self.btn_next = QPushButton("次へ")
        pagination_bar = QHBoxLayout()
        pagination_bar.addStretch(1)
        pagination_bar.addWidget(self.btn_prev)
        pagination_bar.addWidget(self.lbl_page_info)
        pagination_bar.addWidget(self.btn_next)

        # Tabs + table (left)
        self.tabs = QTabWidget()
        self.tables: dict[str, QTableView] = {}
        self.models: dict[str, GroupsTableModel] = {}
        for st in self.STATUSES:
            tv = QTableView()
            model = GroupsTableModel([])
            tv.setModel(model)
            tv.setSortingEnabled(True)  # ソート有効化
            tv.selectionModel().selectionChanged.connect(self._on_selection_changed)
            self.tabs.addTab(tv, st)
            self.tables[st] = tv
            self.models[st] = model
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # Detail panel (right): 選択行の詳細を見やすく表示
        right = QWidget()
        right_layout = QVBoxLayout(right)

        self.detail_title = QLabel("詳細")
        self.detail_title.setStyleSheet("font-weight: bold; font-size: 16px;")
        self.detail_title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        form.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)

        self.lbl_group_name = QLabel("")
        self.lbl_group_name.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_member_count = QLabel("")
        self.lbl_member_count.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_queue_number = QLabel("")
        self.lbl_queue_number.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_nfc = QLabel("")
        self.lbl_nfc.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_registered = QLabel("")
        self.lbl_registered.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_updated = QLabel("")
        self.lbl_updated.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        # ゲームフラグは右側で見やすく表示
        self.lbl_games = QLabel("")
        self.lbl_games.setWordWrap(True)
        self.lbl_games.setAlignment(Qt.AlignLeft | Qt.AlignTop)

        form.addRow("グループ名", self.lbl_group_name)
        form.addRow("人数", self.lbl_member_count)
        form.addRow("呼び出し番号", self.lbl_queue_number)
        form.addRow("状態", self.lbl_status)
        form.addRow("NFCカードIDm", self.lbl_nfc)
        form.addRow("登録日時", self.lbl_registered)
        form.addRow("更新日時", self.lbl_updated)
        form.addRow("ゲーム状況", self.lbl_games)

        # アクションボタン（右下に配置）
        actions_bar = QHBoxLayout()
        self.btn_assign = QPushButton("NFCカードの紐付け")
        self.btn_skip = QPushButton("スキップ")
        self.btn_restore = QPushButton("復活")
        self.btn_call_next = QPushButton("次のグループ呼び出し")
        actions_bar.addStretch(1)
        actions_bar.addWidget(self.btn_call_next)
        actions_bar.addWidget(self.btn_assign)
        actions_bar.addWidget(self.btn_skip)
        actions_bar.addWidget(self.btn_restore)

        right_layout.addWidget(self.detail_title)
        right_layout.addLayout(form)
        right_layout.addStretch(1)
        right_layout.addLayout(actions_bar)

        splitter = QSplitter()
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addLayout(top_bar)
        left_layout.addWidget(self.tabs)
        left_layout.addLayout(pagination_bar)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.addWidget(splitter)
        self.setCentralWidget(root)

        # Wire basics
        self.btn_assign.clicked.connect(self._confirm_assign)
        self.btn_skip.clicked.connect(self._confirm_skip)
        self.btn_restore.clicked.connect(self._confirm_restore)
        self.btn_call_next.clicked.connect(self._confirm_call_next)
        self.reload_btn.clicked.connect(self._reload_current)
        self.search_box.returnPressed.connect(self._reload_current)
        self.btn_prev.clicked.connect(self._prev_page)
        self.btn_next.clicked.connect(self._next_page)

        # Auto-reload timer (30 seconds)
        self.auto_reload_timer = QTimer(self)
        self.auto_reload_timer.timeout.connect(self._reload_current)
        self.auto_reload_timer.start(30000)  # 30秒

        # 初期ロード
        self._reload_current()
        self._update_action_buttons(None)

        # NFCシグナルをスロットに接続
        self.nfc_card_detected.connect(self._handle_nfc_card_ui)

        # NFC読み取り開始（設定が有効な場合）
        if self.nfc_enabled:
            self._start_nfc_reading()

    # ---------- Data loading and UI updates ----------
    def _current_model(self) -> GroupsTableModel:
        return self.models[self.current_status]

    def _on_tab_changed(self, index: int):
        self.current_status = self.STATUSES[index]
        self.current_page = 1
        self._reload_current()

    def _reload_current(self):
        try:
            name_query = self.search_box.text().strip() if self.search_target.currentText() == "名前" else None
            resp = self.api.list_groups(
                page=self.current_page, 
                limit=self.page_limit, 
                status=self.current_status, 
                search=name_query
            )
            rows = [vg.model_dump() for vg in resp.data]
            # 番号検索はクライアント側でフィルタ
            if self.search_target.currentText() == "番号":
                q = self.search_box.text().strip()
                if q:
                    rows = [r for r in rows if q in str(r.get("queue_number", ""))]
            self.current_rows = rows
            self._current_model().setRows(rows)
            
            # ページング情報を更新
            if resp.pagination:
                self.total_pages = resp.pagination.totalPages
                self.lbl_page_info.setText(f"ページ: {self.current_page} / {self.total_pages}")
                self.btn_prev.setEnabled(self.current_page > 1)
                self.btn_next.setEnabled(self.current_page < self.total_pages)
            else:
                self.lbl_page_info.setText("ページ: 1 / 1")
                self.btn_prev.setEnabled(False)
                self.btn_next.setEnabled(False)
            
            self._clear_detail()
        except Exception as e:
            QMessageBox.critical(self, "取得エラー", f"グループ一覧の取得に失敗しました:\n{e}")

    def _prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self._reload_current()

    def _next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self._reload_current()

    def _on_selection_changed(self, *_args):
        idx = self._selected_row_index()
        if idx is None:
            self._clear_detail()
            return
        row = self._current_model().row(idx)
        self._fill_detail(row)
        self._update_action_buttons(row)

    def _selected_row_index(self) -> Optional[int]:
        view = self.tables[self.current_status]
        selected = view.selectionModel().selectedRows()
        if not selected:
            return None
        return selected[0].row()

    def _fill_detail(self, row: dict[str, Any]):
        self.lbl_group_name.setText(str(row.get("group_name", "")))
        self.lbl_member_count.setText(str(row.get("member_count", "")))
        self.lbl_queue_number.setText(str(row.get("queue_number", "")))
        self.lbl_status.setText(str(row.get("status", "")))
        self.lbl_nfc.setText(str(row.get("nfc_card_idm", "")))
        self.lbl_registered.setText(str(row.get("registered_at", "")))
        self.lbl_updated.setText(str(row.get("updated_at", "")))
        games = []
        for k, label in [
            ("codehunter_played", "CodeHunter"),
            ("bugsweeper_played", "BugSweeper"),
            ("classroomfinder_played", "ClassroomFinder"),
            ("datahunting_played", "DataHunting"),
            ("nazotokirush_played", "NazotokiRush"),
        ]:
            v = row.get(k)
            if v is True:
                games.append(f"{label}: ✓")
            elif v is False:
                games.append(f"{label}: ×")
        self.lbl_games.setText("\n".join(games))

    def _clear_detail(self):
        self.lbl_group_name.setText("")
        self.lbl_member_count.setText("")
        self.lbl_queue_number.setText("")
        self.lbl_status.setText("")
        self.lbl_nfc.setText("")
        self.lbl_registered.setText("")
        self.lbl_updated.setText("")
        self.lbl_games.setText("")
        self._update_action_buttons(None)

    def _update_action_buttons(self, row: Optional[dict[str, Any]]):
        if row is None:
            self.btn_assign.setEnabled(False)
            self.btn_skip.setEnabled(False)
            self.btn_restore.setEnabled(False)
            self.btn_call_next.setEnabled(self.current_location == "lobby")
            return

        status = str(row.get("status", ""))

        # 場所に応じたボタン活性制御
        if self.current_location == "lobby":
            # ロビー: スキップ、復活、次のグループ呼び出し
            self.btn_assign.setEnabled(False)
            self.btn_skip.setEnabled(status == "called")
            self.btn_restore.setEnabled(status == "skipped")
            self.btn_call_next.setEnabled(True)
        elif self.current_location == "E101":
            # E101 入り口: NFCカードの紐付けのみ
            self.btn_assign.setEnabled(True)
            self.btn_skip.setEnabled(False)
            self.btn_restore.setEnabled(False)
            self.btn_call_next.setEnabled(False)
        else:
            # デフォルト（全機能）
            self.btn_assign.setEnabled(True)
            self.btn_skip.setEnabled(status == "called")
            self.btn_restore.setEnabled(status == "skipped")
            self.btn_call_next.setEnabled(False)

    def _current_selected_group(self) -> Optional[dict[str, Any]]:
        idx = self._selected_row_index()
        if idx is None:
            return None
        return self._current_model().row(idx)

    # ---------- NFC Reader Management ----------
    def _start_nfc_reading(self):
        """NFC読み取りを開始"""
        if self.nfc_reader.initialize():
            self.nfc_reader.start_reading(self._on_nfc_card_detected)
            print("NFC読み取りを開始しました")
        else:
            print("NFCリーダーが見つかりません（デバッグモード）")

    def _stop_nfc_reading(self):
        """NFC読み取りを停止"""
        if self.nfc_reader.is_running:
            self.nfc_reader.stop_reading()
            print("NFC読み取りを停止しました")

    def _on_nfc_card_detected(self, card_uid: str):
        """
        NFCカードが検出された時のコールバック
        別スレッドから呼ばれるため、シグナルを使ってGUIスレッドに渡す
        """
        # シグナルを発行（自動的にGUIスレッドで実行される）
        self.nfc_card_detected.emit(card_uid)

    def _handle_nfc_card_ui(self, card_uid: str):
        """
        NFCカード検出時のUI処理（GUIスレッド上で実行）
        """
        print(f"[UI] NFCカード検出: {card_uid}")

        # ダイアログが既に開いている場合は無視
        if self.nfc_dialog_open:
            print("[UI] ダイアログが既に開いているため、スキップ")
            return

        # グループが選択されているか確認
        row = self._current_selected_group()
        if not row:
            QMessageBox.warning(
                self,
                "グループ未選択",
                f"NFCカード検出: {card_uid}\n\nグループを選択してから、カードをタッチしてください。"
            )
            self.nfc_reader.reset_cooldown()
            return

        # カード紐付け処理を実行
        self._auto_assign_nfc_card(row, card_uid)

    def _auto_assign_nfc_card(self, row: dict[str, Any], card_uid: str):
        """
        NFCカードを自動で紐付け
        """
        self.nfc_dialog_open = True

        # 確認メッセージ
        current_status = row.get("status", "")
        should_enter = current_status == "called"

        confirm_msg = f"以下のカードを紐付けしますか？\n\nグループ: {row.get('group_name')}\nNFC IDm: {card_uid}"
        if should_enter:
            confirm_msg += "\n\n※入場処理も同時に実行されます"

        ret = QMessageBox.question(
            self,
            "NFCカード紐付け確認",
            confirm_msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )

        if ret != QMessageBox.Yes:
            print("[UI] ユーザーがキャンセルしました")
            self.nfc_dialog_open = False
            self.nfc_reader.reset_cooldown()
            return

        try:
            # 紐付け実行
            self.api.assign_card(row["group_id"], card_uid)

            # 入場処理（called状態の場合）
            if should_enter:
                self.api.enter_venue(row["group_id"])
                QMessageBox.information(
                    self,
                    "完了",
                    "NFCカードの紐付けと入場処理が完了しました。"
                )
            else:
                QMessageBox.information(
                    self,
                    "完了",
                    "NFCカードの紐付けが完了しました。"
                )

            self._reload_current()
        except Exception as e:
            QMessageBox.critical(
                self,
                "エラー",
                f"処理に失敗しました:\n{e}"
            )
        finally:
            self.nfc_dialog_open = False
            # 次のカードを受け付けられるようにリセット
            self.nfc_reader.reset_cooldown()

    # ---------- Settings dialog ----------
    def _open_settings(self):
        dialog = SettingsDialog(self)
        dialog.set_values(
            self.config.get("api_base_url", ""),
            self.config.get("api_key", ""),
            self.config.get("nfc_enabled", False)
        )
        if dialog.exec() == QDialog.Accepted:
            base_url, api_key, nfc_enabled = dialog.get_values()
            self.config["api_base_url"] = base_url
            self.config["api_key"] = api_key
            self.config["nfc_enabled"] = nfc_enabled
            save_config(self.config)

            # APIクライアントを再作成
            self.api.close()
            self.api = KdiXyncApiClient(base_url=base_url, api_key=api_key)

            # NFC設定の変更を反映
            if nfc_enabled != self.nfc_enabled:
                self.nfc_enabled = nfc_enabled
                if nfc_enabled:
                    self._start_nfc_reading()
                else:
                    self._stop_nfc_reading()

            QMessageBox.information(self, "設定", "設定を保存しました。")

    def _change_location(self, location_id: str):
        """場所を変更"""
        self.current_location = location_id
        self.config["location"] = location_id
        save_config(self.config)
        
        # メニューのチェック状態を更新
        for loc_id, action in self.location_actions.items():
            action.setChecked(loc_id == location_id)
        
        # 現在選択中の行のボタン状態を更新
        row = self._current_selected_group()
        self._update_action_buttons(row)
        
        # ウィンドウタイトルに場所を表示
        loc_name = self.LOCATIONS.get(location_id, location_id)
        self.setWindowTitle(f"KDIXync Registration Console - {loc_name}")

    # ---------- Actions with confirmations ----------
    def _confirm(self, title: str, text: str) -> bool:
        ret = QMessageBox.question(self, title, text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return ret == QMessageBox.Yes

    def _confirm_assign(self):
        row = self._current_selected_group()
        if not row:
            QMessageBox.information(self, "情報", "グループを選択してください。")
            return
        
        # カスタムダイアログ作成
        dialog = QDialog(self)
        dialog.setWindowTitle("NFCカードの紐付け")
        dialog.resize(400, 200)
        layout = QVBoxLayout(dialog)
        
        # NFC IDm入力
        layout.addWidget(QLabel("NFCカードIDm"))
        input_idm = QLineEdit()
        input_idm.setPlaceholderText("NFCカードIDmを入力")
        layout.addWidget(input_idm)
        
        # 入場処理オプション（called状態の場合のみ有効、デフォルトON）
        chk_enter = QCheckBox("紐付けと同時に入場処理を行う")
        current_status = row.get("status", "")
        if current_status == "called":
            chk_enter.setChecked(True)  # デフォルトON
            chk_enter.setEnabled(True)
        else:
            chk_enter.setChecked(False)
            chk_enter.setEnabled(False)
            chk_enter.setToolTip("入場処理はcalled状態のグループのみ可能です")
        layout.addWidget(chk_enter)
        
        # ボタン
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        if dialog.exec() != QDialog.Accepted:
            return
        
        nfc_idm = input_idm.text().strip()
        if not nfc_idm:
            QMessageBox.warning(self, "入力エラー", "NFCカードIDmを入力してください。")
            return
        
        should_enter = chk_enter.isChecked() and chk_enter.isEnabled()
        
        # 確認メッセージ
        confirm_msg = f"このカードを紐付けしますか？\nnfc_card_idm={nfc_idm}"
        if should_enter:
            confirm_msg += "\n\n※入場処理も同時に実行されます"
        
        if not self._confirm("確認", confirm_msg):
            return
        
        try:
            # 紐付け実行
            self.api.assign_card(row["group_id"], nfc_idm)
            
            # 入場処理（オプション）
            if should_enter:
                self.api.enter_venue(row["group_id"])
                QMessageBox.information(self, "完了", "NFCカードの紐付けと入場処理が完了しました。")
            else:
                QMessageBox.information(self, "完了", "NFCカードの紐付けが完了しました。")
            
            self._reload_current()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"処理に失敗しました:\n{e}")

    def _confirm_skip(self):
        row = self._current_selected_group()
        if not row:
            QMessageBox.information(self, "情報", "グループを選択してください。")
            return
        if not self._confirm("確認", "このグループをスキップしますか？（called→skipped）"):
            return
        try:
            self.api.skip_group(row["group_id"])
            QMessageBox.information(self, "スキップ", "スキップしました。")
            self._reload_current()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"スキップに失敗しました:\n{e}")

    def _confirm_restore(self):
        row = self._current_selected_group()
        if not row:
            QMessageBox.information(self, "情報", "グループを選択してください。")
            return
        if not self._confirm("確認", "このグループを呼び出し済みに復活しますか？（skipped→called）"):
            return
        try:
            self.api.restore_group(row["group_id"])
            QMessageBox.information(self, "復活", "復活しました。")
            self._reload_current()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"復活に失敗しました:\n{e}")

    def _confirm_call_next(self):
        if not self._confirm("確認", "次のグループを呼び出しますか？"):
            return
        try:
            result = self.api.call_next()
            print(f"[call_next] API Response: {result}")
            print(f"[call_next] Data: {result.data}")
            group_name = result.data.group_name if result.data else "不明"
            queue_number = result.data.queue_number if result.data else "不明"
            print(f"[call_next] Group Name: {group_name}, Queue Number: {queue_number}")
            QMessageBox.information(
                self,
                "呼び出し完了",
                f"次のグループを呼び出しました。\n\nグループ名: {group_name}\n呼び出し番号: {queue_number}"
            )
            self._reload_current()
        except Exception as e:
            print(f"[call_next] Error: {e}")
            QMessageBox.critical(self, "エラー", f"呼び出しに失敗しました:\n{e}")

    def closeEvent(self, event):
        """ウィンドウを閉じる時のクリーンアップ"""
        print("アプリケーションを終了します...")
        # NFC読み取りを停止
        if self.nfc_reader.is_running:
            self.nfc_reader.close()
        # APIクライアントを閉じる
        self.api.close()
        event.accept()


def run_app():
    import sys
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
