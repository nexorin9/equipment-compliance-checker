"""HTML报告生成器单元测试"""

import os
import sys
import tempfile
from datetime import date, datetime

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import (
    CalibrationRecord,
    CalibrationLog,
    ViolationItem,
    ViolationType,
    ComplianceCheckResult,
)
from src.reports.html_generator import (
    generate_html_report,
    _get_priority_label,
    _get_priority_class,
    _group_violations_by_category,
    _group_violations_by_type,
    _build_echarts_pie_data,
)


def create_sample_result() -> ComplianceCheckResult:
    """创建示例检查结果"""
    records = [
        CalibrationRecord(
            record_id="R001",
            device_no="EQ-2024-001",
            device_name="心电图机",
            device_category="心电图机",
            model="ECG-12",
            last_calibration_date="2023-01-15",
            calibration_org="市计量院",
            result="合格",
            next_due_date="2024-01-15"
        ),
        CalibrationRecord(
            record_id="R002",
            device_no="EQ-2024-002",
            device_name="监护仪",
            device_category="监护仪",
            model="PM-9000",
            last_calibration_date="2022-06-01",
            calibration_org="省计量中心",
            result="不合格",
            next_due_date="2023-06-01"
        ),
        CalibrationRecord(
            record_id="R003",
            device_no="EQ-2024-003",
            device_name="呼吸机",
            device_category="呼吸机",
            model="SV300",
            last_calibration_date="2024-02-01",
            calibration_org="市计量院",
            result="合格",
            next_due_date="2025-02-01"
        ),
    ]

    violations = [
        ViolationItem(
            record=records[1],
            violation_type=ViolationType.UNQUALIFIED_IN_USE,
            description="检定结论为不合格，但设备仍在使用",
            detected_date="2024-03-20",
            priority=1
        ),
        ViolationItem(
            record=records[0],
            violation_type=ViolationType.OVERDUE,
            description="超过检定周期30天",
            detected_date="2024-03-20",
            priority=2
        ),
    ]

    summary = {
        "总记录数": 3,
        "违规总数": 2,
        "漏检数": 1,
        "不合格在用数": 1,
        "免检条件不符数": 0,
        "设备未在目录中数": 0,
        "高优先级违规数": 1,
        "中优先级违规数": 1,
        "低优先级违规数": 0,
    }

    return ComplianceCheckResult(
        total_records=3,
        violations=violations,
        summary=summary
    )


def test_priority_functions():
    """测试优先级辅助函数"""
    assert _get_priority_label(1) == "高"
    assert _get_priority_label(2) == "中"
    assert _get_priority_label(3) == "低"
    assert _get_priority_label(99) == "未知"

    assert _get_priority_class(1) == "priority-high"
    assert _get_priority_class(2) == "priority-medium"
    assert _get_priority_class(3) == "priority-low"


def test_group_violations_by_category():
    """测试按类别分组"""
    result = create_sample_result()
    grouped = _group_violations_by_category(result.violations)

    assert "监护仪" in grouped
    assert "心电图机" in grouped
    assert len(grouped["监护仪"]) == 1
    assert len(grouped["心电图机"]) == 1


def test_group_violations_by_type():
    """测试按违规类型分组"""
    result = create_sample_result()
    grouped = _group_violations_by_type(result.violations)

    assert "不合格在用" in grouped
    assert "漏检" in grouped
    assert len(grouped["不合格在用"]) == 1
    assert len(grouped["漏检"]) == 1


def test_build_echarts_pie_data():
    """测试ECharts饼图数据构建"""
    summary = {
        "漏检数": 3,
        "不合格在用数": 1,
        "免检条件不符数": 2,
        "设备未在目录中数": 0,
    }
    data = _build_echarts_pie_data(summary)

    assert len(data) == 4
    names = [d["name"] for d in data]
    assert "漏检" in names
    assert "不合格在用" in names


def test_generate_html_report():
    """测试HTML报告生成"""
    result = create_sample_result()
    current_date = date(2024, 3, 20)

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "report.html")
        generated_path = generate_html_report(
            result=result,
            output_path=output_path,
            current_date=current_date
        )

        assert os.path.exists(generated_path)
        assert generated_path == output_path

        with open(generated_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 验证关键内容
        assert "医疗设备强检合规检查报告" in content
        assert "2024-03-20" in content
        # 合规率: (3-2)/3 = 33.33%
        assert "33.3%" in content or "33.33%" in content
        assert "EQ-2024-001" in content
        assert "EQ-2024-002" in content
        assert "不合格在用" in content
        assert "漏检" in content
        assert "echarts" in content.lower()


def test_generate_html_report_empty_violations():
    """测试无违规时的HTML报告"""
    result = ComplianceCheckResult(
        total_records=10,
        violations=[],
        summary={
            "总记录数": 10,
            "违规总数": 0,
            "漏检数": 0,
            "不合格在用数": 0,
            "免检条件不符数": 0,
            "设备未在目录中数": 0,
            "高优先级违规数": 0,
            "中优先级违规数": 0,
            "低优先级违规数": 0,
        }
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "report.html")
        generated_path = generate_html_report(
            result=result,
            output_path=output_path,
            current_date=date.today()
        )

        assert os.path.exists(generated_path)

        with open(generated_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "100.0%" in content or "100%" in content
        assert "恭喜" in content or "未发现违规项" in content


def test_html_report_with_template():
    """测试使用指定模板生成报告"""
    result = create_sample_result()

    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建测试模板
        template_path = os.path.join(tmpdir, "test_template.html")
        with open(template_path, "w", encoding="utf-8") as f:
            f.write("<html><body><h1>Test Report</h1>{{ current_date }}</body></html>")

        output_path = os.path.join(tmpdir, "report.html")
        generate_html_report(
            result=result,
            output_path=output_path,
            current_date=date(2024, 3, 20),
            template_path=template_path
        )

        with open(output_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "Test Report" in content
        assert "2024-03-20" in content


if __name__ == "__main__":
    test_priority_functions()
    test_group_violations_by_category()
    test_group_violations_by_type()
    test_build_echarts_pie_data()
    test_generate_html_report()
    test_generate_html_report_empty_violations()
    test_html_report_with_template()
    print("All tests passed!")
