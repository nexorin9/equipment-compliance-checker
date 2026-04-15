"""校准记录加载器单元测试"""

import csv
import os
import tempfile
import pytest

from src.loaders.calibration_loader import (
    load_calibration_records_from_csv,
    CalibrationLoadError
)
from src.models import CalibrationLog, CalibrationRecord


class TestLoadCalibrationRecordsFromCsv:
    """测试CSV加载功能"""

    def test_load_valid_csv(self):
        """测试加载有效CSV文件"""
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
            result = load_calibration_records_from_csv(csv_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 2

            # 验证第一条记录
            rec1 = result.records[0]
            assert rec1.record_id == "REC001"
            assert rec1.device_no == "EQ-2024-001"
            assert rec1.device_name == "心电图机A"
            assert rec1.device_category == "心电图机"
            assert rec1.model == "ECG-9000"
            assert rec1.last_calibration_date == "2024-01-15"
            assert rec1.calibration_org == "计量检定所"
            assert rec1.result == "合格"
            assert rec1.next_due_date == "2025-01-15"

            # 验证第二条记录
            rec2 = result.records[1]
            assert rec2.record_id == "REC002"
            assert rec2.device_no == "EQ-2024-002"
        finally:
            os.unlink(csv_path)

    def test_load_csv_with_missing_fields(self):
        """测试加载CSV时缺失字段处理"""
        csv_content = """设备编号,设备名称,设备类别
EQ-001,心电图机A,心电图机
EQ-002,监护仪B,监护仪
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            result = load_calibration_records_from_csv(csv_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 2

            # 验证缺失字段被填充为默认值
            rec1 = result.records[0]
            assert rec1.device_no == "EQ-001"
            assert rec1.record_id.startswith("AUTO_")  # 自动生成ID
            assert rec1.model is None
            assert rec1.result is None
        finally:
            os.unlink(csv_path)

    def test_load_csv_with_chinese_headers(self):
        """测试加载使用中文表头的CSV"""
        csv_content = """记录ID,设备编号,设备名称,设备类别,型号,上次校准日期,校准机构,检定结论,下次校准到期日
REC001,EQ-001,心电图机A,心电图机,ECG-9000,2024-01-15,计量检定所,合格,2025-01-15
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            result = load_calibration_records_from_csv(csv_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 1
            assert result.records[0].record_id == "REC001"
            assert result.records[0].device_no == "EQ-001"
        finally:
            os.unlink(csv_path)

    def test_load_csv_with_gbk_encoding(self):
        """测试加载GBK编码的CSV"""
        csv_content = """record_id,device_no,device_name,device_category,model,last_calibration_date,calibration_org,result,next_due_date
REC001,EQ-001,心电图机A,心电图机,ECG-9000,2024-01-15,计量检定所,合格,2025-01-15
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="gbk"
        ) as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            result = load_calibration_records_from_csv(csv_path, encoding="gbk")
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 1
            assert result.records[0].device_name == "心电图机A"
        finally:
            os.unlink(csv_path)

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        with pytest.raises(CalibrationLoadError) as exc_info:
            load_calibration_records_from_csv("/nonexistent/path/file.csv")
        assert "不存在" in str(exc_info.value)

    def test_load_empty_csv(self):
        """测试加载空CSV文件"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("")
            csv_path = f.name

        try:
            with pytest.raises(CalibrationLoadError) as exc_info:
                load_calibration_records_from_csv(csv_path)
            assert "为空" in str(exc_info.value)
        finally:
            os.unlink(csv_path)

    def test_load_csv_without_record_id(self):
        """测试CSV缺少record_id字段但其他字段完整"""
        csv_content = """device_no,device_name,device_category,model,last_calibration_date,calibration_org,result,next_due_date
EQ-001,心电图机A,心电图机,ECG-9000,2024-01-15,计量检定所,合格,2025-01-15
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            result = load_calibration_records_from_csv(csv_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 1
            assert result.records[0].record_id.startswith("AUTO_")  # 自动生成
            assert result.records[0].device_no == "EQ-001"
        finally:
            os.unlink(csv_path)

    def test_load_csv_auto_detect_encoding(self):
        """测试CSV自动检测编码"""
        csv_content = """record_id,device_no,device_name,device_category,model,last_calibration_date,calibration_org,result,next_due_date
REC001,EQ-001,心电图机A,心电图机,ECG-9000,2024-01-15,计量检定所,合格,2025-01-15
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="gbk"
        ) as f:
            f.write(csv_content)
            csv_path = f.name

        try:
            # 不指定编码，让函数自动检测
            result = load_calibration_records_from_csv(csv_path, encoding="utf-8")
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 1
            assert result.records[0].device_name == "心电图机A"
        finally:
            os.unlink(csv_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
