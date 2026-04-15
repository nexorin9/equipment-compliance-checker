"""强检目录JSON加载器"""

import json
from pathlib import Path
from typing import List

from ..models import InspectionItem, NationalInspectionDir


class DirectoryLoadError(Exception):
    """强检目录加载错误"""
    pass


def load_national_inspection_dir(json_path: str) -> NationalInspectionDir:
    """
    从JSON文件加载强检目录

    Args:
        json_path: JSON文件路径

    Returns:
        NationalInspectionDir: 强检目录对象

    Raises:
        DirectoryLoadError: 文件不存在或格式错误
    """
    path = Path(json_path)

    # 检查文件是否存在
    if not path.exists():
        raise DirectoryLoadError(f"强检目录文件不存在: {json_path}")

    # 读取文件内容
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except IOError as e:
        raise DirectoryLoadError(f"读取强检目录文件失败: {e}")

    # 解析JSON
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise DirectoryLoadError(f"强检目录JSON格式错误: {e}")

    # 验证数据结构
    if not isinstance(data, dict):
        raise DirectoryLoadError("强检目录JSON根对象必须是字典")

    if "items" not in data:
        raise DirectoryLoadError("强检目录JSON缺少 'items' 字段")

    items_data = data.get("items", [])
    if not isinstance(items_data, list):
        raise DirectoryLoadError("强检目录 'items' 必须是列表")

    # 解析每个强检项目
    items: List[InspectionItem] = []
    for idx, item_data in enumerate(items_data):
        if not isinstance(item_data, dict):
            raise DirectoryLoadError(f"第 {idx + 1} 个强检项目格式错误，必须是字典")

        # 提取必需字段
        device_category = item_data.get("device_category")
        item_name = item_data.get("item_name")
        inspection_standard = item_data.get("inspection_standard")
        check_period_days = item_data.get("check_period_days")

        # 验证必需字段
        if not device_category:
            raise DirectoryLoadError(f"第 {idx + 1} 个强检项目缺少 'device_category' 字段")
        if not item_name:
            raise DirectoryLoadError(f"第 {idx + 1} 个强检项目缺少 'item_name' 字段")
        if not inspection_standard:
            raise DirectoryLoadError(f"第 {idx + 1} 个强检项目缺少 'inspection_standard' 字段")
        if check_period_days is None:
            raise DirectoryLoadError(f"第 {idx + 1} 个强检项目缺少 'check_period_days' 字段")

        # 验证check_period_days是整数
        if not isinstance(check_period_days, int) or check_period_days <= 0:
            raise DirectoryLoadError(
                f"第 {idx + 1} 个强检项目的 'check_period_days' 必须是正整数"
            )

        # 创建强检项目对象
        inspection_item = InspectionItem(
            device_category=device_category,
            item_name=item_name,
            inspection_standard=inspection_standard,
            check_period_days=check_period_days,
            exemption_condition=item_data.get("exemption_condition"),
            notes=item_data.get("notes")
        )
        items.append(inspection_item)

    return NationalInspectionDir(items=items)