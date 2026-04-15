"""强检合规检查主引擎

整合所有检测规则，执行完整合规检查流程，返回检查结果和统计摘要。
"""

from datetime import date
from typing import List, Dict

from ..models import (
    CalibrationLog,
    NationalInspectionDir,
    ComplianceCheckResult,
    ViolationItem,
    ViolationType,
)
from .rules import (
    check_overdue,
    check_unqualified_in_use,
    check_exemption_mismatch,
    check_not_in_directory,
)


class ComplianceEngine:
    """强检合规检查引擎

    整合所有检测规则，执行完整的设备合规检查。
    """

    def __init__(self):
        """初始化合规检查引擎"""
        pass

    def run_check(
        self,
        calibration_records: CalibrationLog,
        inspection_dir: NationalInspectionDir,
        current_date: date = None,
    ) -> ComplianceCheckResult:
        """
        执行完整的合规检查

        Args:
            calibration_records: 校准记录集合
            inspection_dir: 国家强检目录
            current_date: 检查日期，默认为今天

        Returns:
            合规检查结果，包含所有违规项和统计摘要
        """
        if current_date is None:
            current_date = date.today()

        records = calibration_records.records
        total_records = len(records)

        # 执行各项检测规则
        overdue_violations = check_overdue(records, inspection_dir, current_date)
        unqualified_violations = check_unqualified_in_use(records)
        exemption_violations = check_exemption_mismatch(
            records, inspection_dir, current_date
        )
        not_in_dir_violations = check_not_in_directory(records, inspection_dir)

        # 合并所有违规项
        all_violations: List[ViolationItem] = []
        all_violations.extend(overdue_violations)
        all_violations.extend(unqualified_violations)
        all_violations.extend(exemption_violations)
        all_violations.extend(not_in_dir_violations)

        # 生成统计摘要
        summary = self._generate_summary(all_violations, total_records)

        return ComplianceCheckResult(
            total_records=total_records,
            violations=all_violations,
            summary=summary,
        )

    def _generate_summary(
        self, violations: List[ViolationItem], total_records: int
    ) -> Dict[str, int]:
        """
        生成违规统计摘要

        Args:
            violations: 违规项列表
            total_records: 总记录数

        Returns:
            统计摘要字典
        """
        summary: Dict[str, int] = {
            "总记录数": total_records,
            "违规总数": len(violations),
            "漏检数": 0,
            "不合格在用数": 0,
            "免检条件不符数": 0,
            "设备未在目录中数": 0,
            "高优先级违规数": 0,
            "中优先级违规数": 0,
            "低优先级违规数": 0,
        }

        # 按违规类型统计
        for v in violations:
            if v.violation_type == ViolationType.OVERDUE:
                summary["漏检数"] += 1
            elif v.violation_type == ViolationType.UNQUALIFIED_IN_USE:
                summary["不合格在用数"] += 1
            elif v.violation_type == ViolationType.EXEMPTION_MISMATCH:
                summary["免检条件不符数"] += 1
            elif v.violation_type == ViolationType.NOT_IN_DIRECTORY:
                summary["设备未在目录中数"] += 1

        # 按优先级统计
        for v in violations:
            if v.priority == 1:
                summary["高优先级违规数"] += 1
            elif v.priority == 2:
                summary["中优先级违规数"] += 1
            elif v.priority == 3:
                summary["低优先级违规数"] += 1

        return summary

    def get_compliance_rate(self, result: ComplianceCheckResult) -> float:
        """
        计算合规率

        Args:
            result: 合规检查结果

        Returns:
            合规率（0-100）
        """
        if result.total_records == 0:
            return 100.0
        compliant_count = result.total_records - len(result.violations)
        return round(compliant_count / result.total_records * 100, 2)
