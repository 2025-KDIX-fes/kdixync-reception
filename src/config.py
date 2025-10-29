from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any


DEFAULT_CONFIG = {
    "api_base_url": "https://dev.kdixync-api.kdixfes.com/api/v1",
    "api_key": "",
    "location": "E101",  # デフォルトは入り口
}


def get_config_path() -> Path:
    """設定ファイルパス（ユーザーホーム/.kdixync_config.json）"""
    return Path.home() / ".kdixync_config.json"


def load_config() -> Dict[str, Any]:
    """設定ファイルを読み込む。存在しない場合はデフォルト値を返す"""
    path = get_config_path()
    if not path.exists():
        return DEFAULT_CONFIG.copy()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {**DEFAULT_CONFIG, **data}
    except Exception:
        return DEFAULT_CONFIG.copy()


def save_config(config: Dict[str, Any]) -> None:
    """設定ファイルに保存"""
    path = get_config_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

