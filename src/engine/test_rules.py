"""规则引擎单元测试"""

import pytest
from datetime import date, timedelta

from src.models import (
    CalibrationRecord,
    NationalInspectionDir,
    InspectionItem,
    ViolationType,
)
from src.engine.rules import (
    check_overdue,
    check_unqualified_in_use,
    check_exemption_mismatch,
    check_not_in_directory,
)


@pytest.fixture
def sample_inspection_dir():
    """创建示例强检目录"""
    items = [
        InspectionItem(
            device_category="心电图机",
            item_name="心电图机强检",
            inspection_standard="JJG 543-2008",
            check_period_days=365,  # 1年
            exemption_condition="购置后2年内",
        ),
        InspectionItem(
            device_category="监护仪",
            item_name="多参数监护仪强检",
            inspection_standard="JJG 760-2003",
            check_period_days=365,  # 1年
        ),
        InspectionItem(
            device_category="输液泵",
            item_name="输液泵强检",
            inspection_standard="JJF 1259-2010",
            check_period_days=182,  # 半年
        ),
    ]
    return NationalInspectionDir(items=items)


@pytest.fixture
def sample_records():
    """创建示例校准记录"""
    today = date.today()
    records = [
        # 正常设备（未超期）
        CalibrationRecord(
            record_id="R001",
            device_no="ECG-001",
            device_name="心电图机A",
            device_category="心电图机",
            last_calibration_date=(today - timedelta(days=100)).strftime("%Y-%m-%d"),
            result="合格",
        ),
        # 漏检设备（超期1年）
        CalibrationRecord(
            record_id="R002",
            device_no="ECG-002",
            device_name="心电图机B",
            device_category="心电图机",
            last_calibration_date=(today - timedelta(days=500)).strftime("%Y-%m-%d"),
            result="合格",
        ),
        # 正常设备（刚检定）
        CalibrationRecord(
            record_id="R003",
            device_no="MON-001",
            device_name="监护仪A",
            device_category="监护仪",
            last_calibration_date=(today - timedelta(days=30)).strftime("%Y-%m-%d"),
            result="合格",
        ),
        # 漏检设备（超期半年）
        CalibrationRecord(
            record_id="R004",
            device_no="INF-001",
            device_name="输液泵A",
            device_category="输液泵",
            last_calibration_date=(today - timedelta(days=300)).strftime("%Y-%m-%d"),
            result="合格",
        ),
        # 没有校准日期的设备（跳过）
        CalibrationRecord(
            record_id="R005",
            device_no="ECG-003",
            device_name="心电图机C",
            device_category="心电图机",
            last_calibration_date=None,
            result="合格",
        ),
        # 不在目录中的设备
        CalibrationRecord(
            record_id="R006",
            device_no="XYZ-001",
            device_name="新设备X",
            device_category="新类别",
            last_calibration_date=(today - timedelta(days=100)).strftime("%Y-%m-%d"),
            result="合格",
        ),
    ]
    return records


class TestCheckOverdue:
    """测试 check_overdue 函数"""

    def test_detects_overdue_equipment(self, sample_inspection_dir, sample_records):
        """测试检测到超期设备"""
        today = date.today()
        violations = check_overdue(sample_records, sample_inspection_dir, today)

        # 应该检测到2个漏检设备：心电图机B和输液泵A
        assert len(violations) == 2

        # 检查违规类型
        violation_types = [v.violation_type for v in violations]
        assert all(vt == ViolationType.OVERDUE for vt in violation_types)

    def test_no_overdue_when_current(self, sample_inspection_dir):
        """测试当设备都在检定期内时没有违规"""
        today = date.today()
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                last_calibration_date=(today - timedelta(days=100)).strftime("%Y-%m-%d"),
                result="合格",
            ),
        ]
        violations = check_overdue(records, sample_inspection_dir, today)
        assert len(violations) == 0

    def test_overdue_exactly_at_due_date(self, sample_inspection_dir):
        """测试刚好到期的设备不算超期"""
        today = date.today()
        # 上次检定是365天前，今天刚好到期
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                last_calibration_date=(today - timedelta(days=365)).strftime("%Y-%m-%d"),
                result="合格",
            ),
        ]
        violations = check_overdue(records, sample_inspection_dir, today)
        # 刚好到期不算超期
        assert len(violations) == 0

    def test_overdue_one_day_past(self, sample_inspection_dir):
        """测试超期一天的情况"""
        today = date.today()
        # 上次检定是366天前，今天超期1天
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                last_calibration_date=(today - timedelta(days=366)).strftime("%Y-%m-%d"),
                result="合格",
            ),
        ]
        violations = check_overdue(records, sample_inspection_dir, today)
        assert len(violations) == 1
        assert "超期" in violations[0].description

    def test_skips_records_without_calibration_date(self, sample_inspection_dir):
        """测试跳过没有校准日期的记录"""
        today = date.today()
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                last_calibration_date=None,
                result="合格",
            ),
        ]
        violations = check_overdue(records, sample_inspection_dir, today)
        assert len(violations) == 0

    def test_priority_is_medium(self, sample_inspection_dir):
        """测试漏检的优先级为2（中优先级）"""
        today = date.today()
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                last_calibration_date=(today - timedelta(days=500)).strftime("%Y-%m-%d"),
                result="合格",
            ),
        ]
        violations = check_overdue(records, sample_inspection_dir, today)
        assert len(violations) == 1
        assert violations[0].priority == 2


class TestCheckUnqualifiedInUse:
    """测试 check_unqualified_in_use 函数"""

    def test_detects_unqualified_equipment(self):
        """测试检测到不合格但仍在用的设备"""
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                result="不合格",
            ),
            CalibrationRecord(
                record_id="R002",
                device_no="ECG-002",
                device_name="心电图机B",
                device_category="心电图机",
                result="合格",
            ),
        ]
        violations = check_unqualified_in_use(records)
        assert len(violations) == 1
        assert violations[0].violation_type == ViolationType.UNQUALIFIED_IN_USE
        assert violations[0].priority == 1  # 高优先级

    def test_detects_scrapped_equipment(self):
        """测试检测到报废设备"""
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                result="报废",
            ),
        ]
        violations = check_unqualified_in_use(records)
        assert len(violations) == 1

    def test_no_violation_for_qualified(self):
        """测试合格设备不违规"""
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                result="合格",
            ),
        ]
        violations = check_unqualified_in_use(records)
        assert len(violations) == 0


class TestCheckNotInDirectory:
    """测试 check_not_in_directory 函数"""

    def test_detects_category_not_in_directory(self, sample_inspection_dir):
        """测试检测到类别不在目录中的设备"""
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="NEW-001",
                device_name="新类别设备",
                device_category="完全不认识的类别",
                result="合格",
            ),
        ]
        violations = check_not_in_directory(records, sample_inspection_dir)
        assert len(violations) == 1
        assert violations[0].violation_type == ViolationType.NOT_IN_DIRECTORY
        assert violations[0].priority == 3  # 低优先级

    def test_no_violation_for_known_category(self, sample_inspection_dir):
        """测试已知类别不违规"""
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                result="合格",
            ),
        ]
        violations = check_not_in_directory(records, sample_inspection_dir)
        assert len(violations) == 0


class TestCheckExemptionMismatch:
    """测试 check_exemption_mismatch 函数"""

    def test_detects_exemption_with_time_limit(self, sample_inspection_dir):
        """测试检测到带时间限制的免检条件不符"""
        today = date.today()
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                result="免检",  # 标记为免检
            ),
        ]
        violations = check_exemption_mismatch(records, sample_inspection_dir, today)
        # 心电图机的免检条件是"购置后2年内"，属于有时间限制的免检条件
        assert len(violations) == 1
        assert violations[0].violation_type == ViolationType.EXEMPTION_MISMATCH
        assert violations[0].priority == 2  # 中优先级

    def test_no_violation_for_unlimited_exemption(self, sample_inspection_dir):
        """测试无限期免检条件不违规"""
        today = date.today()
        # 监护仪没有免检条件
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="MON-001",
                device_name="监护仪A",
                device_category="监护仪",
                result="免检",
            ),
        ]
        violations = check_exemption_mismatch(records, sample_inspection_dir, today)
        # 监护仪没有免检条件，不应触发检测
        assert len(violations) == 0

    def test_no_violation_for_qualified_result(self, sample_inspection_dir):
        """测试合格结果不违规"""
        today = date.today()
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                result="合格",
            ),
        ]
        violations = check_exemption_mismatch(records, sample_inspection_dir, today)
        assert len(violations) == 0

    def test_detects_various_exemption_keywords(self, sample_inspection_dir):
        """测试各种免检关键词都能被识别"""
        today = date.today()
        keywords = ["免检", "豁免", "无需检定", "免于检定"]
        records = [
            CalibrationRecord(
                record_id=f"R{i:03d}",
                device_no=f"ECG-{i:03d}",
                device_name=f"心电图机{i}",
                device_category="心电图机",
                result=keyword,
            )
            for i, keyword in enumerate(keywords)
        ]
        violations = check_exemption_mismatch(records, sample_inspection_dir, today)
        # 所有带时间限制免检条件的设备都应被检测
        assert len(violations) == len(keywords)

    def test_priority_is_medium(self, sample_inspection_dir):
        """测试免检条件不符的优先级为2（中优先级）"""
        today = date.today()
        records = [
            CalibrationRecord(
                record_id="R001",
                device_no="ECG-001",
                device_name="心电图机A",
                device_category="心电图机",
                result="免检",
            ),
        ]
        violations = check_exemption_mismatch(records, sample_inspection_dir, today)
        assert len(violations) == 1
        assert violations[0].priority == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])