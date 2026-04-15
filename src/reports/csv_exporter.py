"""CSV 导出功能

将违规项列表导出为标准 CSV 文件（含设备编号、设备名称、设备类别、
违规类型、违规描述、优先级），供 Excel 进一步分析。
"""

import csv
import os
from typing import List

from ..models import ComplianceCheckResult, ViolationItem


# CSV 表头
CSV_HEADERS = [
    "设备编号",
    "设备名称",
    "设备类别",
    "型号",
    "违规类型",
    "违规描述",
    "优先级",
    "优先级标签",
    "检测日期",
    "校准机构",
    "上次校准日期",
    "下次校准到期日",
]


def _get_priority_label(priority: int) -> str:
    """获取优先级标签"""
    labels = {1: "高优先级", 2: "中优先级", 3: "低优先级"}
    return labels.get(priority, "未知")


def _violation_item_to_row(violation: ViolationItem) -> List[str]:
    """将违规项转换为 CSV 行"""
    record = violation.record
    return [
        record.device_no or "",
        record.device_name or "",
        record.device_category or "",
        record.model or "",
        violation.violation_type.value,
        violation.description or "",
        str(violation.priority),
        _get_priority_label(violation.priority),
        violation.detected_date or "",
        record.calibration_org or "",
        record.last_calibration_date or "",
        record.next_due_date or "",
    ]


def export_violations_to_csv(
    result: ComplianceCheckResult,
    output_path: str,
    include_headers: bool = True,
) -> str:
    """
    将违规项列表导出为 CSV 文件

    Args:
        result: 合规检查结果
        output_path: 输出文件路径
        include_headers: 是否包含表头行

    Returns:
        输出文件的绝对路径
    """
    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    # 写入 CSV 文件（utf-8-sig 编码便于 Excel 打开）
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)

        if include_headers:
            writer.writerow(CSV_HEADERS)

        for violation in result.violations:
            writer.writerow(_violation_item_to_row(violation))

    return os.path.abspath(output_path)


def export_summary_to_csv(
    result: ComplianceCheckResult,
    output_path: str,
) -> str:
    """
    将汇总统计导出为 CSV 文件

    Args:
        result: 合规检查结果
        output_path: 输出文件路径

    Returns:
        输出文件的绝对路径
    """
    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    # 构建汇总数据
    summary_data = [
        ["汇总项", "数量"],
        ["设备总数", result.total_records],
        ["违规总数", result.summary.get("违规总数", 0)],
        ["漏检数", result.summary.get("漏检数", 0)],
        ["不合格在用数", result.summary.get("不合格在用数", 0)],
        ["免检条件不符数", result.summary.get("免检条件不符数", 0)],
        ["设备未在目录中数", result.summary.get("设备未在目录中数", 0)],
        ["高优先级违规数", result.summary.get("高优先级违规数", 0)],
        ["中优先级违规数", result.summary.get("中优先级违规数", 0)],
        ["低优先级违规数", result.summary.get("低优先级违规数", 0)],
    ]

    # 按设备类别统计
    categories = set(
        v.record.device_category for v in result.violations if v.record.device_category
    )
    for category in sorted(categories):
        count = sum(
            1 for v in result.violations if v.record.device_category == category
        )
        summary_data.append([f"{category} 违规数", count])

    # 写入 CSV 文件
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        for row in summary_data:
            writer.writerow(row)

    return os.path.abspath(output_path)