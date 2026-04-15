"""CSV 导出器单元测试"""

import csv
import os
import tempfile
from datetime import date

import pytest

from src.models import (
    CalibrationRecord,
    ComplianceCheckResult,
    ViolationItem,
    ViolationType,
)
from src.reports.csv_exporter import (
    CSV_HEADERS,
    _get_priority_label,
    _violation_item_to_row,
    export_violations_to_csv,
    export_summary_to_csv,
)


class TestGetPriorityLabel:
    """测试优先级标签获取"""

    def test_high_priority(self):
        assert _get_priority_label(1) == "高优先级"

    def test_medium_priority(self):
        assert _get_priority_label(2) == "中优先级"

    def test_low_priority(self):
        assert _get_priority_label(3) == "低优先级"

    def test_unknown_priority(self):
        assert _get_priority_label(99) == "未知"


class TestViolationItemToRow:
    """测试违规项转行"""

    def test_basic_conversion(self):
        record = CalibrationRecord(
            record_id="R001",
            device_no="EQ-2024-001",
            device_name="心电图机",
            device_category="心电图机",
            model="ECG-1200",
            last_calibration_date="2023-01-15",
            calibration_org="市计量院",
            result="合格",
            next_due_date="2024-01-15",
        )
        violation = ViolationItem(
            record=record,
            violation_type=ViolationType.OVERDUE,
            description="设备超过检定周期",
            detected_date="2024-06-01",
            priority=1,
        )

        row = _violation_item_to_row(violation)

        assert row[0] == "EQ-2024-001"
        assert row[1] == "心电图机"
        assert row[2] == "心电图机"
        assert row[3] == "ECG-1200"
        assert row[4] == "漏检"
        assert row[5] == "设备超过检定周期"
        assert row[6] == "1"
        assert row[7] == "高优先级"
        assert row[8] == "2024-06-01"
        assert row[9] == "市计量院"
        assert row[10] == "2023-01-15"
        assert row[11] == "2024-01-15"

    def test_empty_fields(self):
        record = CalibrationRecord(
            record_id="R002",
            device_no="",
            device_name="",
            device_category="",
        )
        violation = ViolationItem(
            record=record,
            violation_type=ViolationType.UNQUALIFIED_IN_USE,
            description="",
            detected_date="",
            priority=2,
        )

        row = _violation_item_to_row(violation)

        assert row[0] == ""
        assert row[1] == ""
        assert row[5] == ""
        assert row[7] == "中优先级"


class TestExportViolationsToCsv:
    """测试违规项 CSV 导出"""

    def test_export_empty_violations(self):
        result = ComplianceCheckResult(total_records=10, violations=[], summary={})

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8-sig"
        ) as f:
            temp_path = f.name

        try:
            output_path = export_violations_to_csv(result, temp_path)
            assert os.path.exists(output_path)

            with open(output_path, "r", encoding="utf-8-sig") as f:
                reader = csv.reader(f)
                rows = list(reader)

            # 只有表头
            assert len(rows) == 1
            assert rows[0] == CSV_HEADERS
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def test_export_with_violations(self):
        record1 = CalibrationRecord(
            record_id="R001",
            device_no="EQ-001",
            device_name="监护仪",
            device_category="监护仪",
            model="PM-9000",
            last_calibration_date="2023-01-01",
            calibration_org="省计量院",
            result="合格",
            next_due_date="2024-01-01",
        )
        record2 = CalibrationRecord(
            record_id="R002",
            device_no="EQ-002",
            device_name="输液泵",
            device_category="输液泵",
            model="IP-500",
            last_calibration_date="2022-06-01",
            calibration_org="",
            result="不合格",
            next_due_date="2023-06-01",
        )

        violations = [
            ViolationItem(
                record=record1,
                violation_type=ViolationType.OVERDUE,
                description="超过检定周期 180 天",
                detected_date="2024-06-01",
                priority=1,
            ),
            ViolationItem(
                record=record2,
                violation_type=ViolationType.UNQUALIFIED_IN_USE,
                description="设备检定不合格但仍在使用",
                detected_date="2024-06-01",
                priority=1,
            ),
        ]

        result = ComplianceCheckResult(
            total_records=50,
            violations=violations,
            summary={"违规总数": 2},
        )

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8-sig"
        ) as f:
            temp_path = f.name

        try:
            output_path = export_violations_to_csv(result, temp_path)
            assert os.path.exists(output_path)

            with open(output_path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                rows = list(reader)

            # 表头 + 2 条数据
            assert len(rows) == 3
            assert rows[0] == CSV_HEADERS
            assert rows[1][0] == "EQ-001"
            assert rows[1][4] == "漏检"
            assert rows[2][0] == "EQ-002"
            assert rows[2][4] == "不合格在用"
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def test_export_creates_directory(self):
        result = ComplianceCheckResult(total_records=0, violations=[], summary={})

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "subdir", "output.csv")
            result_path = export_violations_to_csv(result, output_path)

            assert os.path.exists(result_path)

    def test_export_without_headers(self):
        record = CalibrationRecord(
            record_id="R001",
            device_no="EQ-001",
            device_name="测试设备",
            device_category="测试类别",
        )
        violation = ViolationItem(
            record=record,
            violation_type=ViolationType.NOT_IN_DIRECTORY,
            description="测试",
            detected_date="2024-06-01",
            priority=3,
        )
        result = ComplianceCheckResult(
            total_records=1, violations=[violation], summary={}
        )

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8-sig"
        ) as f:
            temp_path = f.name

        try:
            export_violations_to_csv(result, temp_path, include_headers=False)

            with open(temp_path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                rows = list(reader)

            # 无表头，只有数据行
            assert len(rows) == 1
            assert rows[0][0] == "EQ-001"
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestExportSummaryToCsv:
    """测试汇总 CSV 导出"""

    def test_export_summary(self):
        record = CalibrationRecord(
            record_id="R001",
            device_no="EQ-001",
            device_name="设备1",
            device_category="监护仪",
        )
        violations = [
            ViolationItem(
                record=record,
                violation_type=ViolationType.OVERDUE,
                description="超期",
                detected_date="2024-06-01",
                priority=1,
            )
        ]

        result = ComplianceCheckResult(
            total_records=100,
            violations=violations,
            summary={
                "违规总数": 10,
                "漏检数": 5,
                "不合格在用数": 3,
                "免检条件不符数": 1,
                "设备未在目录中数": 1,
                "高优先级违规数": 3,
                "中优先级违规数": 5,
                "低优先级违规数": 2,
            },
        )

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8-sig"
        ) as f:
            temp_path = f.name

        try:
            output_path = export_summary_to_csv(result, temp_path)
            assert os.path.exists(output_path)

            with open(output_path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                rows = list(reader)

            # 检查汇总项
            summary_dict = {row[0]: row[1] for row in rows}
            assert summary_dict["设备总数"] == "100"
            assert summary_dict["违规总数"] == "10"
            assert summary_dict["漏检数"] == "5"
            assert summary_dict["高优先级违规数"] == "3"
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)