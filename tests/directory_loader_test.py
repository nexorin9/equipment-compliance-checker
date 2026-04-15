"""强检目录JSON加载器单元测试"""

import json
import os
import tempfile
import pytest

from src.loaders.directory_loader import (
    load_national_inspection_dir,
    DirectoryLoadError
)
from src.models import NationalInspectionDir, InspectionItem


class TestLoadNationalInspectionDir:
    """测试load_national_inspection_dir函数"""

    def _create_temp_json(self, data: dict) -> str:
        """创建临时JSON文件"""
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path

    def test_load_valid_directory(self):
        """测试加载有效的强检目录"""
        data = {
            "items": [
                {
                    "device_category": "心电图机",
                    "item_name": "心电图机检定",
                    "inspection_standard": "JJG 543-2008",
                    "check_period_days": 365,
                    "exemption_condition": "非强制检定设备",
                    "notes": "仅供参考"
                },
                {
                    "device_category": "监护仪",
                    "item_name": "心电监护仪检定",
                    "inspection_standard": "JJG 760-2003",
                    "check_period_days": 180
                }
            ]
        }
        path = self._create_temp_json(data)

        try:
            result = load_national_inspection_dir(path)

            assert isinstance(result, NationalInspectionDir)
            assert len(result.items) == 2
            assert result.items[0].device_category == "心电图机"
            assert result.items[0].item_name == "心电图机检定"
            assert result.items[0].inspection_standard == "JJG 543-2008"
            assert result.items[0].check_period_days == 365
            assert result.items[0].exemption_condition == "非强制检定设备"
            assert result.items[0].notes == "仅供参考"
            assert result.items[1].device_category == "监护仪"
            assert result.items[1].check_period_days == 180
        finally:
            os.unlink(path)

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        with pytest.raises(DirectoryLoadError) as exc_info:
            load_national_inspection_dir("/nonexistent/path/directory.json")
        assert "不存在" in str(exc_info.value)

    def test_load_invalid_json_format(self):
        """测试加载无效的JSON格式"""
        fd, path = tempfile.mkstemp(suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("{ invalid json content }")

            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "JSON格式错误" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_load_missing_items_field(self):
        """测试加载缺少items字段的JSON"""
        data = {"categories": []}
        path = self._create_temp_json(data)

        try:
            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "缺少 'items' 字段" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_load_empty_items(self):
        """测试加载空的items列表"""
        data = {"items": []}
        path = self._create_temp_json(data)

        try:
            result = load_national_inspection_dir(path)
            assert isinstance(result, NationalInspectionDir)
            assert len(result.items) == 0
        finally:
            os.unlink(path)

    def test_load_item_missing_required_field(self):
        """测试加载缺少必需字段的强检项目"""
        data = {
            "items": [
                {
                    "device_category": "心电图机",
                    # 缺少 item_name
                    "inspection_standard": "JJG 543-2008",
                    "check_period_days": 365
                }
            ]
        }
        path = self._create_temp_json(data)

        try:
            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "缺少 'item_name' 字段" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_load_item_invalid_check_period(self):
        """测试加载无效的检定周期"""
        data = {
            "items": [
                {
                    "device_category": "心电图机",
                    "item_name": "心电图机检定",
                    "inspection_standard": "JJG 543-2008",
                    "check_period_days": -1  # 无效的负数
                }
            ]
        }
        path = self._create_temp_json(data)

        try:
            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "必须是正整数" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_load_item_check_period_not_integer(self):
        """测试检定周期不是整数"""
        data = {
            "items": [
                {
                    "device_category": "心电图机",
                    "item_name": "心电图机检定",
                    "inspection_standard": "JJG 543-2008",
                    "check_period_days": "365"  # 字符串类型
                }
            ]
        }
        path = self._create_temp_json(data)

        try:
            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "必须是正整数" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_items_must_be_list(self):
        """测试items必须是列表"""
        data = {"items": "not a list"}
        path = self._create_temp_json(data)

        try:
            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "必须是列表" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_item_must_be_dict(self):
        """测试每个item必须是字典"""
        data = {"items": ["string item", 123]}
        path = self._create_temp_json(data)

        try:
            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "必须是字典" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_root_must_be_dict(self):
        """测试根对象必须是字典"""
        fd, path = tempfile.mkstemp(suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(["array", "not", "allowed"], f)

            with pytest.raises(DirectoryLoadError) as exc_info:
                load_national_inspection_dir(path)
            assert "根对象必须是字典" in str(exc_info.value)
        finally:
            os.unlink(path)

    def test_optional_fields(self):
        """测试可选字段为空或不存在"""
        data = {
            "items": [
                {
                    "device_category": "心电图机",
                    "item_name": "心电图机检定",
                    "inspection_standard": "JJG 543-2008",
                    "check_period_days": 365
                    # exemption_condition 和 notes 省略
                }
            ]
        }
        path = self._create_temp_json(data)

        try:
            result = load_national_inspection_dir(path)
            assert len(result.items) == 1
            assert result.items[0].exemption_condition is None
            assert result.items[0].notes is None
        finally:
            os.unlink(path)

    def test_get_item_by_category(self):
        """测试按设备类别查找强检项目"""
        data = {
            "items": [
                {
                    "device_category": "心电图机",
                    "item_name": "心电图机检定",
                    "inspection_standard": "JJG 543-2008",
                    "check_period_days": 365
                },
                {
                    "device_category": "监护仪",
                    "item_name": "监护仪检定",
                    "inspection_standard": "JJG 760-2003",
                    "check_period_days": 180
                },
                {
                    "device_category": "心电图机",
                    "item_name": "心电图机附件检定",
                    "inspection_standard": "JJG 543-2008",
                    "check_period_days": 365
                }
            ]
        }
        path = self._create_temp_json(data)

        try:
            result = load_national_inspection_dir(path)
            ecg_items = result.get_item_by_category("心电图机")
            assert len(ecg_items) == 2
            assert all(item.device_category == "心电图机" for item in ecg_items)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])