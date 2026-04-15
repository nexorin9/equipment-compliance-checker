"""校准记录JSON加载器单元测试"""

import json
import tempfile
from pathlib import Path

import pytest

from src.loaders.calibration_loader import (
    CalibrationLoadError,
    load_calibration_records_from_json,
)


class TestLoadCalibrationRecordsFromJson:
    """测试 load_calibration_records_from_json 函数"""

    def test_load_from_dict_format(self, tmp_path):
        """测试字典格式 {"records": [...]}"""
        data = {
            "records": [
                {
                    "record_id": "R001",
                    "device_no": "EQ-2024-001",
                    "device_name": "心电图机",
                    "device_category": "心电类",
                    "model": "ECG-12",
                    "last_calibration_date": "2024-01-15",
                    "calibration_org": "中国计量科学研究院",
                    "result": "合格",
                    "next_due_date": "2025-01-15",
                },
                {
                    "device_no": "EQ-2024-002",
                    "device_name": "监护仪",
                    "device_category": "监护类",
                    "result": "合格",
                },
            ]
        }

        file_path = tmp_path / "test_records.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        log = load_calibration_records_from_json(str(file_path))

        assert len(log.records) == 2
        assert log.records[0].record_id == "R001"
        assert log.records[0].device_no == "EQ-2024-001"
        assert log.records[0].device_name == "心电图机"
        assert log.records[0].device_category == "心电类"
        assert log.records[1].record_id == "AUTO_0002"  # 自动生成ID

    def test_load_from_calibration_records_format(self, tmp_path):
        """测试字典格式 {"calibration_records": [...]}"""
        data = {
            "calibration_records": [
                {
                    "record_id": "R100",
                    "device_no": "EQ-2024-010",
                    "device_name": "呼吸机",
                    "device_category": "呼吸类",
                    "model": "SV300",
                    "last_calibration_date": "2024-03-01",
                    "calibration_org": "北京市医疗器械检验所",
                    "result": "合格",
                    "next_due_date": "2025-03-01",
                }
            ]
        }

        file_path = tmp_path / "test_records2.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        log = load_calibration_records_from_json(str(file_path))

        assert len(log.records) == 1
        assert log.records[0].record_id == "R100"
        assert log.records[0].device_name == "呼吸机"

    def test_load_from_list_format(self, tmp_path):
        """测试直接列表格式 [...]"""
        data = [
            {
                "record_id": "R200",
                "device_no": "EQ-2024-020",
                "device_name": "X光机",
                "device_category": "放射类",
                "result": "待检",
            },
            {
                "device_no": "EQ-2024-021",
                "device_name": "CT",
                "device_category": "放射类",
                "result": "不合格",
            },
        ]

        file_path = tmp_path / "test_records3.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        log = load_calibration_records_from_json(str(file_path))

        assert len(log.records) == 2
        assert log.records[0].record_id == "R200"
        assert log.records[1].device_no == "EQ-2024-021"

    def test_load_with_chinese_keys(self, tmp_path):
        """测试中文键名"""
        data = {
            "records": [
                {
                    "记录ID": "R300",
                    "设备编号": "EQ-2024-030",
                    "设备名称": "超声诊断仪",
                    "设备类别": "超声类",
                    "型号": "APLIO",
                    "上次校准日期": "2024-06-01",
                    "校准机构": "广州医疗器械检验中心",
                    "检定结论": "合格",
                    "下次校准到期日": "2025-06-01",
                }
            ]
        }

        file_path = tmp_path / "test_records4.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        log = load_calibration_records_from_json(str(file_path))

        assert len(log.records) == 1
        assert log.records[0].record_id == "R300"
        assert log.records[0].device_no == "EQ-2024-030"
        assert log.records[0].device_name == "超声诊断仪"

    def test_file_not_found(self):
        """测试文件不存在"""
        with pytest.raises(CalibrationLoadError, match="文件不存在"):
            load_calibration_records_from_json("不存在文件.json")

    def test_invalid_json_format(self, tmp_path):
        """测试不支持的JSON格式"""
        data = {"other_field": "value"}

        file_path = tmp_path / "invalid.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        with pytest.raises(CalibrationLoadError, match="JSON格式不支持"):
            load_calibration_records_from_json(str(file_path))

    def test_empty_records(self, tmp_path):
        """测试空记录列表"""
        data = {"records": []}

        file_path = tmp_path / "empty.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        with pytest.raises(CalibrationLoadError, match="校准记录列表为空"):
            load_calibration_records_from_json(str(file_path))

    def test_invalid_json_syntax(self, tmp_path):
        """测试JSON语法错误"""
        file_path = tmp_path / "syntax_error.json"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("{invalid json}")

        with pytest.raises(CalibrationLoadError, match="JSON解析错误"):
            load_calibration_records_from_json(str(file_path))

    def test_auto_generate_record_id(self, tmp_path):
        """测试自动生成record_id"""
        data = {
            "records": [
                {
                    "device_no": "EQ-2024-040",
                    "device_name": "生化分析仪",
                    "device_category": "检验类",
                    "result": "合格",
                }
            ]
        }

        file_path = tmp_path / "test_auto_id.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

        log = load_calibration_records_from_json(str(file_path))

        assert len(log.records) == 1
        assert log.records[0].record_id == "AUTO_0001"
        assert log.records[0].device_no == "EQ-2024-040"