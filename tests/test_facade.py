"""统一数据加载接口单元测试"""

import csv
import json
import os
import tempfile
import pytest

from src.loaders import (
    load_calibration_records,
    UnsupportedFileTypeError,
    CalibrationLoadError,
)
from src.models import CalibrationLog


class TestLoadCalibrationRecordsFacade:
    """测试统一数据加载接口"""

    def test_load_csv_file(self):
        """测试加载CSV文件"""
        csv_content = """record_id,device_no,device_name,device_category,model,last_calibration_date,calibration_org,result,next_due_date
REC001,EQ-2024-001,心电图机A,心电图机,ECG-9000,2024-01-15,计量检定所,合格,2025-01-15
REC002,EQ-2024-002,监护仪B,监护仪,MON-5000,2023-06-20,计量检定所,合格,2024-06-20
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            result = load_calibration_records(csv_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 2
            assert result.records[0].record_id == "REC001"
            assert result.records[1].record_id == "REC002"
        finally:
            os.unlink(csv_path)

    def test_load_json_file(self):
        """测试加载JSON文件"""
        json_data = {
            "records": [
                {
                    "record_id": "REC001",
                    "device_no": "EQ-2024-001",
                    "device_name": "心电图机A",
                    "device_category": "心电图机",
                    "model": "ECG-9000",
                    "last_calibration_date": "2024-01-15",
                    "calibration_org": "计量检定所",
                    "result": "合格",
                    "next_due_date": "2025-01-15"
                },
                {
                    "record_id": "REC002",
                    "device_no": "EQ-2024-002",
                    "device_name": "监护仪B",
                    "device_category": "监护仪",
                    "model": "MON-5000",
                    "last_calibration_date": "2023-06-20",
                    "calibration_org": "计量检定所",
                    "result": "合格",
                    "next_due_date": "2024-06-20"
                }
            ]
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(json_data, f, ensure_ascii=False)
            json_path = f.name

        try:
            result = load_calibration_records(json_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 2
            assert result.records[0].record_id == "REC001"
            assert result.records[1].record_id == "REC002"
        finally:
            os.unlink(json_path)

    def test_load_xlsx_file(self):
        """测试加载Excel文件"""
        try:
            from openpyxl import Workbook
        except ImportError:
            pytest.skip("openpyxl not installed")

        from openpyxl import Workbook

        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=".xlsx", delete=False
        ) as f:
            xlsx_path = f.name

        try:
            wb = Workbook()
            ws = wb.active
            ws.title = "校准记录"

            # 写入表头
            headers = [
                "record_id", "device_no", "device_name", "device_category",
                "model", "last_calibration_date", "calibration_org",
                "result", "next_due_date"
            ]
            ws.append(headers)

            # 写入数据
            ws.append([
                "REC001", "EQ-2024-001", "心电图机A", "心电图机",
                "ECG-9000", "2024-01-15", "计量检定所", "合格", "2025-01-15"
            ])
            ws.append([
                "REC002", "EQ-2024-002", "监护仪B", "监护仪",
                "MON-5000", "2023-06-20", "计量检定所", "合格", "2024-06-20"
            ])

            wb.save(xlsx_path)
            wb.close()

            result = load_calibration_records(xlsx_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 2
            assert result.records[0].record_id == "REC001"
            assert result.records[1].record_id == "REC002"
        finally:
            if os.path.exists(xlsx_path):
                os.unlink(xlsx_path)

    def test_load_xls_file(self):
        """测试加载老版本Excel文件(.xls)

        注意：openpyxl不支持.xls格式，此测试验证错误正确传播
        """
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=".xls", delete=False
        ) as f:
            # 写入一个假的xls文件头
            f.write(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")
            xls_path = f.name

        try:
            # openpyxl不支持.xls，应该抛出CalibrationLoadError
            with pytest.raises(CalibrationLoadError) as exc_info:
                load_calibration_records(xls_path)
            assert "无法打开Excel文件" in str(exc_info.value)
        finally:
            if os.path.exists(xls_path):
                os.unlink(xls_path)

    def test_unsupported_file_type(self):
        """测试不支持的文件类型"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as f:
            f.write("some content")
            txt_path = f.name

        try:
            with pytest.raises(UnsupportedFileTypeError) as exc_info:
                load_calibration_records(txt_path)
            assert "不支持" in str(exc_info.value)
        finally:
            os.unlink(txt_path)

    def test_file_not_found(self):
        """测试文件不存在"""
        with pytest.raises(FileNotFoundError) as exc_info:
            load_calibration_records("/nonexistent/path/calibration_records.csv")
        assert "不存在" in str(exc_info.value)

    def test_csv_load_error_propagation(self):
        """测试CSV加载错误正确传播"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("")  # 空文件
            csv_path = f.name

        try:
            with pytest.raises(CalibrationLoadError) as exc_info:
                load_calibration_records(csv_path)
            assert "为空" in str(exc_info.value)
        finally:
            os.unlink(csv_path)

    def test_json_load_error_propagation(self):
        """测试JSON加载错误正确传播"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            f.write("{ invalid json }")  # 无效JSON
            json_path = f.name

        try:
            with pytest.raises(CalibrationLoadError) as exc_info:
                load_calibration_records(json_path)
            assert "JSON" in str(exc_info.value) or "解析" in str(exc_info.value)
        finally:
            os.unlink(json_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])