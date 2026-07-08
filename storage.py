"""JSON 文件数据存储层，负责待办事项的持久化。"""

import json
import os
import sys
from datetime import datetime

APP_DATA_DIR_NAME = "justdoit"
LEGACY_APP_DATA_DIR_NAMES = ("todo-desk",)


def _linux_data_home():
    return os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")


def _app_dir():
    if getattr(sys, "frozen", False):
        if sys.platform.startswith("linux"):
            return os.path.join(_linux_data_home(), APP_DATA_DIR_NAME)
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _legacy_data_files():
    if getattr(sys, "frozen", False) and sys.platform.startswith("linux"):
        return [os.path.join(_linux_data_home(), name, "todos.json") for name in LEGACY_APP_DATA_DIR_NAMES]
    return []


DEFAULT_DATA_FILE = os.path.join(_app_dir(), "todos.json")
DEFAULT_CATEGORIES = ["工作", "学习", "生活", "运动健康", "财务", "其他"]
VALID_PRIORITIES = {"低", "普通", "中", "高", "紧急"}


def _repair_text(value):
    """尽量修复旧文件中 UTF-8 被按 GBK 读写后留下的乱码。"""
    text = str(value)
    if text in DEFAULT_CATEGORIES:
        return text
    known = {"ѧϰ": "学习", "瀛︿範": "学习", "宸ヤ綔": "工作", "鐢熸椿": "生活", "鍏朵粬": "其他"}
    if text in known:
        return known[text]
    if [ord(ch) for ch in text] == [0x467, 0x3F0]:
        return "学习"
    try:
        repaired = text.encode("gbk").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text
    return repaired if repaired.strip() else text


def _default_todo():
    """返回空的数据结构。"""
    return {
        "categories": list(DEFAULT_CATEGORIES),
        "items": [],
    }


def _split_tags(tags):
    if isinstance(tags, str):
        return [_repair_text(tag).strip() for tag in tags.replace("，", ",").split(",") if _repair_text(tag).strip()]
    if isinstance(tags, list):
        return [_repair_text(tag).strip() for tag in tags if _repair_text(tag).strip()]
    return []


def _normalize_data(data):
    """补齐缺失字段，避免旧数据影响页面渲染。"""
    if not isinstance(data, dict):
        return _default_todo()

    categories = data.get("categories")
    if not isinstance(categories, list) or not categories:
        categories = list(DEFAULT_CATEGORIES)

    normalized_categories = []
    for category in categories:
        name = _repair_text(category).strip()
        if name and name not in normalized_categories:
            normalized_categories.append(name)
    if "其他" not in normalized_categories:
        normalized_categories.append("其他")

    normalized_items = []
    for item in data.get("items", []):
        if not isinstance(item, dict):
            continue
        category = item.get("category") if item.get("category") in normalized_categories else "其他"
        priority = item.get("priority") if item.get("priority") in VALID_PRIORITIES else "中"
        created_at = item.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M")
        normalized_items.append({
            "id": item.get("id") or datetime.now().strftime("%Y%m%d%H%M%S%f"),
            "title": _repair_text(item.get("title", "")).strip() or "未命名任务",
            "category": category,
            "priority": priority,
            "due_date": str(item.get("due_date", "")).strip(),
            "due_time": str(item.get("due_time", "")).strip(),
            "reminder_time": str(item.get("reminder_time", "")).strip(),
            "notes": _repair_text(item.get("notes", "")).strip(),
            "tags": _split_tags(item.get("tags", [])),
            "completed": bool(item.get("completed", False)),
            "created_at": created_at,
            "updated_at": item.get("updated_at") or created_at,
        })

    return {
        "categories": normalized_categories,
        "items": normalized_items,
    }


def load_data(filepath=DEFAULT_DATA_FILE):
    """从 JSON 文件加载数据，文件不存在时返回默认结构。"""
    if not os.path.exists(filepath):
        for legacy_filepath in _legacy_data_files():
            if os.path.exists(legacy_filepath):
                try:
                    with open(legacy_filepath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    return _normalize_data(data)
                except (json.JSONDecodeError, IOError, UnicodeDecodeError):
                    break
        return _default_todo()
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return _normalize_data(data)
    except (json.JSONDecodeError, IOError, UnicodeDecodeError):
        return _default_todo()


def save_data(data, filepath=DEFAULT_DATA_FILE):
    """保存数据到 JSON 文件。"""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(_normalize_data(data), f, ensure_ascii=False, indent=2)


def create_item(
    title,
    category="其他",
    priority="中",
    due_date="",
    due_time="",
    reminder_time="",
    notes="",
    tags=None,
):
    """创建一条待办事项。"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return {
        "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "title": title,
        "category": category,
        "priority": priority,
        "due_date": due_date,
        "due_time": due_time,
        "reminder_time": reminder_time,
        "notes": notes,
        "tags": tags or [],
        "completed": False,
        "created_at": now,
        "updated_at": now,
    }


def add_item(data, item):
    """添加待办事项到数据。"""
    data["items"].append(item)


def update_item(data, item_id, updates):
    """更新指定待办事项。"""
    for item in data["items"]:
        if item["id"] == item_id:
            item.update(updates)
            item["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            return True
    return False


def delete_item(data, item_id):
    """删除指定待办事项。"""
    data["items"] = [it for it in data["items"] if it["id"] != item_id]


def toggle_item(data, item_id):
    """切换待办事项的完成状态。"""
    for item in data["items"]:
        if item["id"] == item_id:
            item["completed"] = not item["completed"]
            item["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            return True
    return False


def add_category(data, name):
    """添加新分类，已存在则跳过。"""
    name = name.strip()
    if name and name not in data["categories"]:
        data["categories"].append(name)
        return True
    return False


def delete_category(data, name):
    """删除分类，同时将该分类下的待办事项移至'其他'。"""
    if name in data["categories"] and len(data["categories"]) > 1:
        data["categories"].remove(name)
        for item in data["items"]:
            if item["category"] == name:
                item["category"] = "其他"
        return True
    return False


def filter_items(data, category="全部", status="全部", keyword=""):
    """按分类、状态、关键字筛选待办事项。"""
    result = data["items"]
    if category != "全部":
        result = [it for it in result if it["category"] == category]
    if status == "未完成":
        result = [it for it in result if not it["completed"]]
    elif status == "已完成":
        result = [it for it in result if it["completed"]]
    if keyword:
        kw = keyword.lower()
        result = [
            it for it in result
            if kw in it["title"].lower()
            or kw in it.get("notes", "").lower()
            or any(kw in tag.lower() for tag in it.get("tags", []))
        ]
    return result









