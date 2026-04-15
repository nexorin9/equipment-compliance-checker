"""校准记录Excel加载器单元测试"""

import os
import tempfile
import pytest
from datetime import datetime, date

from src.loaders.calibration_loader import (
    load_calibration_records_from_excel,
    CalibrationLoadError
)
from src.models import CalibrationLog, CalibrationRecord


class TestLoadCalibrationRecordsFromExcel:
    """测试Excel加载功能"""

    def test_load_valid_excel(self):
        """测试加载有效Excel文件"""
        from openpyxl import Workbook

        # 创建测试Excel文件
        wb = Workbook()
        ws = wb.active
        ws.title = "校准记录"

        # 写入表头
        headers = ["record_id", "device_no", "device_name", "device_category",
                   "model", "last_calibration_date", "calibration_org",
                   "result", "next_due_date"]
        ws.append(headers)

        # 写入数据行
        ws.append(["REC001", "EQ-2024-001", "心电图机A", "心电图机",
                   "ECG-9000", "2024-01-15", "计量检定所", "合格", "2025-01-15"])
        ws.append(["REC002", "EQ-2024-002", "监护仪B", "监护仪",
                   "MON-5000", "2023-06-20", "计量检定所", "合格", "2024-06-20"])

        # 保存到临时文件
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name
        wb.save(xlsx_path)
        wb.close()

        try:
            result = load_calibration_records_from_excel(xlsx_path)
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
            os.unlink(xlsx_path)

    def test_load_excel_with_chinese_headers(self):
        """测试加载使用中文表头的Excel"""
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active

        # 写入中文表头
        headers = ["记录ID", "设备编号", "设备名称", "设备类别", "型号",
                   "上次校准日期", "校准机构", "检定结论", "下次校准到期日"]
        ws.append(headers)

        # 写入数据行
        ws.append(["REC001", "EQ-001", "心电图机A", "心电图机",
                   "ECG-9000", "2024-01-15", "计量检定所", "合格", "2025-01-15"])

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name
        wb.save(xlsx_path)
        wb.close()

        try:
            result = load_calibration_records_from_excel(xlsx_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 1
            assert result.records[0].record_id == "REC001"
            assert result.records[0].device_no == "EQ-001"
        finally:
            os.unlink(xlsx_path)

    def test_load_excel_with_date_objects(self):
        """测试加载包含Python日期对象的Excel"""
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active

        headers = ["record_id", "device_no", "device_name", "device_category",
                   "model", "last_calibration_date", "calibration_org",
                   "result", "next_due_date"]
        ws.append(headers)

        # 写入数据行，日期使用Python date对象
        ws.append([
            "REC001", "EQ-001", "心电图机A", "心电图机",
            "ECG-9000", date(2024, 1, 15), "计量检定所", "合格", date(2025, 1, 15)
        ])

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name
        wb.save(xlsx_path)
        wb.close()

        try:
            result = load_calibration_records_from_excel(xlsx_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 1
            # 日期应被转换为字符串格式
            assert result.records[0].last_calibration_date == "2024-01-15"
            assert result.records[0].next_due_date == "2025-01-15"
        finally:
            os.unlink(xlsx_path)

    def test_load_excel_with_missing_fields(self):
        """测试加载Excel时缺失字段处理"""
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active

        # 只有部分列
        headers = ["设备编号", "设备名称", "设备类别"]
        ws.append(headers)

        ws.append(["EQ-001", "心电图机A", "心电图机"])
        ws.append(["EQ-002", "监护仪B", "监护仪"])

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name
        wb.save(xlsx_path)
        wb.close()

        try:
            result = load_calibration_records_from_excel(xlsx_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 2

            # 验证缺失字段被填充为默认值
            rec1 = result.records[0]
            assert rec1.device_no == "EQ-001"
            assert rec1.record_id.startswith("AUTO_")  # 自动生成ID
            assert rec1.model is None
            assert rec1.result is None
        finally:
            os.unlink(xlsx_path)

    def test_load_excel_with_empty_rows(self):
        """测试加载Excel时跳过空行"""
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active

        headers = ["record_id", "device_no", "device_name", "device_category"]
        ws.append(headers)

        ws.append(["REC001", "EQ-001", "心电图机A", "心电图机"])
        ws.append([])  # 空行
        ws.append(["REC002", "EQ-002", "监护仪B", "监护仪"])

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name
        wb.save(xlsx_path)
        wb.close()

        try:
            result = load_calibration_records_from_excel(xlsx_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 2  # 空行被跳过
        finally:
            os.unlink(xlsx_path)

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        with pytest.raises(CalibrationLoadError) as exc_info:
            load_calibration_records_from_excel("/nonexistent/path/file.xlsx")
        assert "不存在" in str(exc_info.value)

    def test_load_unsupported_file_type(self):
        """测试加载不支持的文件类型"""
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"test content")
            txt_path = f.name

        try:
            with pytest.raises(CalibrationLoadError) as exc_info:
                load_calibration_records_from_excel(txt_path)
            assert "不支持的文件类型" in str(exc_info.value)
        finally:
            os.unlink(txt_path)

    def test_load_empty_excel(self):
        """测试加载空Excel文件（只有表头）"""
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        headers = ["record_id", "device_no", "device_name", "device_category"]
        ws.append(headers)

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name
        wb.save(xlsx_path)
        wb.close()

        try:
            with pytest.raises(CalibrationLoadError) as exc_info:
                load_calibration_records_from_excel(xlsx_path)
            assert "没有找到有效的校准记录" in str(exc_info.value)
        finally:
            os.unlink(xlsx_path)

    def test_load_excel_without_record_id(self):
        """测试Excel缺少record_id字段但其他字段完整"""
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active

        headers = ["device_no", "device_name", "device_category", "model",
                   "last_calibration_date", "calibration_org", "result", "next_due_date"]
        ws.append(headers)

        ws.append(["EQ-001", "心电图机A", "心电图机",
                   "ECG-9000", "2024-01-15", "计量检定所", "合格", "2025-01-15"])

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            xlsx_path = f.name
        wb.save(xlsx_path)
        wb.close()

        try:
            result = load_calibration_records_from_excel(xlsx_path)
            assert isinstance(result, CalibrationLog)
            assert len(result.records) == 1
            assert result.records[0].record_id.startswith("AUTO_")  # 自动生成
            assert result.records[0].device_no == "EQ-001"
        finally:
            os.unlink(xlsx_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])