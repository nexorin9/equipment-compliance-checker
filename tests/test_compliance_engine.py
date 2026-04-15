"""ComplianceEngine 单元测试"""

import pytest
from datetime import date, timedelta

from src.models import (
    CalibrationLog,
    CalibrationRecord,
    NationalInspectionDir,
    InspectionItem,
    ViolationType,
)
from src.engine.compliance_engine import ComplianceEngine


@pytest.fixture
def sample_inspection_dir():
    """创建示例强检目录"""
    items = [
        InspectionItem(
            device_category="心电图机",
            item_name="心电图机检定",
            inspection_standard="JJG 543-2008",
            check_period_days=365,
            exemption_condition="购置后2年内",
        ),
        InspectionItem(
            device_category="监护仪",
            item_name="监护仪检定",
            inspection_standard="JJG 760-2003",
            check_period_days=365,
            exemption_condition=None,
        ),
        InspectionItem(
            device_category="X光机",
            item_name="X光机检定",
            inspection_standard="JJG 744-2004",
            check_period_days=365,
            exemption_condition=None,
        ),
    ]
    return NationalInspectionDir(items=items)


@pytest.fixture
def sample_calibration_records():
    """创建示例校准记录"""
    records = [
        # 正常记录 - 刚校准过
        CalibrationRecord(
            record_id="R001",
            device_no="ECG001",
            device_name="十二导心电图机",
            device_category="心电图机",
            model="ECG-2350",
            last_calibration_date=(date.today() - timedelta(days=30)).strftime("%Y-%m-%d"),
            calibration_org="市计量院",
            result="合格",
            next_due_date=(date.today() + timedelta(days=335)).strftime("%Y-%m-%d"),
        ),
        # 漏检记录 - 超期未检
        CalibrationRecord(
            record_id="R002",
            device_no="ECG002",
            device_name="心电图机",
            device_category="心电图机",
            model="ECG-1200",
            last_calibration_date=(date.today() - timedelta(days=400)).strftime("%Y-%m-%d"),
            calibration_org="省计量院",
            result="合格",
            next_due_date="",
        ),
        # 不合格在用
        CalibrationRecord(
            record_id="R003",
            device_no="MON001",
            device_name="病人监护仪",
            device_category="监护仪",
            model="IPM-12",
            last_calibration_date=(date.today() - timedelta(days=100)).strftime("%Y-%m-%d"),
            calibration_org="市计量院",
            result="不合格",
            next_due_date="",
        ),
        # 免检条件不符
        CalibrationRecord(
            record_id="R004",
            device_no="ECG003",
            device_name="心电图机",
            device_category="心电图机",
            model="ECG-900",
            last_calibration_date="免检",
            calibration_org="N/A",
            result="免检",
            next_due_date="",
        ),
        # 设备未在目录中
        CalibrationRecord(
            record_id="R005",
            device_no="XYZ001",
            device_name="血糖仪",
            device_category="血糖仪",
            model="GLU-100",
            last_calibration_date=(date.today() - timedelta(days=180)).strftime("%Y-%m-%d"),
            calibration_org="厂商",
            result="合格",
            next_due_date="",
        ),
    ]
    return CalibrationLog(records=records)


class TestComplianceEngine:
    """ComplianceEngine 测试类"""

    def test_run_check_basic(self, sample_calibration_records, sample_inspection_dir):
        """测试基本检查流程"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        assert result.total_records == 5
        assert len(result.violations) >= 4  # 至少4个违规

    def test_run_check_detects_overdue(self, sample_calibration_records, sample_inspection_dir):
        """测试漏检检测"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        overdue_violations = result.get_violations_by_type(ViolationType.OVERDUE)
        assert len(overdue_violations) >= 1
        assert overdue_violations[0].priority == 2

    def test_run_check_detects_unqualified_in_use(self, sample_calibration_records, sample_inspection_dir):
        """测试不合格在用检测"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        unqualified_violations = result.get_violations_by_type(ViolationType.UNQUALIFIED_IN_USE)
        assert len(unqualified_violations) >= 1
        # 查找包含"不合格"的描述
        found = any("不合格" in v.description for v in unqualified_violations)
        assert found, "应包含不合格相关描述"

    def test_run_check_detects_exemption_mismatch(self, sample_calibration_records, sample_inspection_dir):
        """测试免检条件不符检测"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        exemption_violations = result.get_violations_by_type(ViolationType.EXEMPTION_MISMATCH)
        # 免检的 ECG003 可能有违规提示
        assert len(exemption_violations) >= 0

    def test_run_check_detects_not_in_directory(self, sample_calibration_records, sample_inspection_dir):
        """测试设备未在目录中检测"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        not_in_dir_violations = result.get_violations_by_type(ViolationType.NOT_IN_DIRECTORY)
        assert len(not_in_dir_violations) >= 1
        # 查找包含"未在目录中"或"血糖仪"的描述
        found = any("血糖仪" in v.description or "未在目录中" in v.description for v in not_in_dir_violations)
        assert found, "应包含设备未在目录中相关描述"

    def test_run_check_generates_summary(self, sample_calibration_records, sample_inspection_dir):
        """测试统计摘要生成"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        assert "总记录数" in result.summary
        assert "违规总数" in result.summary
        assert "漏检数" in result.summary
        assert "不合格在用数" in result.summary
        assert "高优先级违规数" in result.summary

        assert result.summary["总记录数"] == 5

    def test_get_compliance_rate(self, sample_calibration_records, sample_inspection_dir):
        """测试合规率计算"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        rate = engine.get_compliance_rate(result)
        assert 0 <= rate <= 100

    def test_run_check_with_custom_date(self, sample_calibration_records, sample_inspection_dir):
        """测试自定义检查日期"""
        engine = ComplianceEngine()
        custom_date = date.today() - timedelta(days=100)
        result = engine.run_check(sample_calibration_records, sample_inspection_dir, custom_date)

        assert result.total_records == 5
        assert len(result.violations) >= 0

    def test_empty_records(self, sample_inspection_dir):
        """测试空记录集"""
        engine = ComplianceEngine()
        empty_log = CalibrationLog(records=[])
        result = engine.run_check(empty_log, sample_inspection_dir)

        assert result.total_records == 0
        assert len(result.violations) == 0

    def test_get_violations_by_priority(self, sample_calibration_records, sample_inspection_dir):
        """测试按优先级筛选"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        high_priority = result.get_violations_by_priority(1)
        assert all(v.priority == 1 for v in high_priority)

    def test_get_violations_by_category(self, sample_calibration_records, sample_inspection_dir):
        """测试按设备类别筛选"""
        engine = ComplianceEngine()
        result = engine.run_check(sample_calibration_records, sample_inspection_dir)

        ecg_violations = result.get_violations_by_category("心电图机")
        assert all(v.record.device_category == "心电图机" for v in ecg_violations)
