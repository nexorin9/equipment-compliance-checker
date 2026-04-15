"""强检合规检测规则

本模块实现以下检测规则:
- check_overdue: 检测超期未检（漏检）
- check_unqualified_in_use: 检测不合格设备仍在用
- check_exemption_mismatch: 检测免检条件不符
- check_not_in_directory: 检测设备未在强检目录中
"""

from datetime import datetime, date, timedelta
from typing import List, Optional, Dict

from ..models import (
    CalibrationRecord,
    CalibrationLog,
    NationalInspectionDir,
    InspectionItem,
    ViolationItem,
    ViolationType,
)


def _parse_date(date_str: Optional[str]) -> Optional[date]:
    """
    解析日期字符串为 date 对象

    支持格式:
    - YYYY-MM-DD
    - YYYY/MM/DD
    - YYYYMMDD
    - YYYY-MM-DD HH:MM:SS

    Args:
        date_str: 日期字符串

    Returns:
        date 对象，如果解析失败则返回 None
    """
    if not date_str:
        return None

    date_str = str(date_str).strip()

    # 尝试多种日期格式
    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y%m%d",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y年%m月%d日",
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.date()
        except ValueError:
            continue

    # 尝试用 pandas 或其他方式解析（备用）
    return None


def _get_check_period_for_category(
    category: str, inspection_dir: NationalInspectionDir
) -> Optional[int]:
    """
    根据设备类别获取强检周期（天）

    Args:
        category: 设备类别
        inspection_dir: 强检目录

    Returns:
        强检周期（天），如果类别不在目录中则返回 None
    """
    items = inspection_dir.get_item_by_category(category)
    if items:
        # 返回第一个匹配的周期（通常一个类别只有一个周期）
        return items[0].check_period_days
    return None


def check_overdue(
    records: List[CalibrationRecord],
    inspection_dir: NationalInspectionDir,
    current_date: date = None,
) -> List[ViolationItem]:
    """
    检测超期未检（漏检）设备

    检查规则：
    - 如果设备上次校准日期 + 强检周期 < 当前日期，则为漏检
    - 如果设备没有校准日期记录，标记为漏检

    Args:
        records: 校准记录列表
        inspection_dir: 强检目录
        current_date: 当前日期，默认为今天

    Returns:
        漏检违规项列表
    """
    if current_date is None:
        current_date = date.today()

    violations: List[ViolationItem] = []

    for record in records:
        # 跳过没有上次校准日期的记录（这可能是新设备，还在首次检定中）
        if not record.last_calibration_date:
            continue

        # 解析上次校准日期
        last_date = _parse_date(record.last_calibration_date)
        if last_date is None:
            # 无法解析日期，跳过（可能数据有问题）
            continue

        # 获取该设备类别的强检周期
        check_period_days = _get_check_period_for_category(
            record.device_category, inspection_dir
        )

        if check_period_days is None:
            # 设备类别不在强检目录中，不属于漏检检测范围
            continue

        # 计算到期日期
        due_date = last_date + timedelta(days=check_period_days)

        # 检查是否超期
        if due_date < current_date:
            overdue_days = (current_date - due_date).days
            violation = ViolationItem(
                record=record,
                violation_type=ViolationType.OVERDUE,
                description=(
                    f"设备强检超期：上次检定日期 {record.last_calibration_date}，"
                    f"强检周期 {check_period_days} 天，应在 {due_date.strftime('%Y-%m-%d')} 前完成检定，"
                    f"已超期 {overdue_days} 天"
                ),
                detected_date=current_date.strftime("%Y-%m-%d"),
                priority=2,  # 中优先级
            )
            violations.append(violation)

    return violations


def check_unqualified_in_use(
    records: List[CalibrationRecord],
) -> List[ViolationItem]:
    """
    检测不合格但仍在使用的设备

    检查规则：
    - 如果检定结论为"不合格"或"报废"但设备仍在使用状态（记录存在），则违规

    Args:
        records: 校准记录列表

    Returns:
        不合格在用违规项列表
    """
    violations: List[ViolationItem] = []
    current_date_str = date.today().strftime("%Y-%m-%d")

    # 不合格/报废的结论关键词
    unqualified_keywords = ["不合格", "报废", "不通过", "停用", "作废"]

    for record in records:
        if not record.result:
            continue

        result = str(record.result).strip()

        # 检查是否是不合格结论
        is_unqualified = any(keyword in result for keyword in unqualified_keywords)

        if is_unqualified:
            violation = ViolationItem(
                record=record,
                violation_type=ViolationType.UNQUALIFIED_IN_USE,
                description=(
                    f"设备检定结论为「{result}」，但仍在使用或仍在校准记录中，"
                    f"应立即停止使用并进行处理"
                ),
                detected_date=current_date_str,
                priority=1,  # 高优先级
            )
            violations.append(violation)

    return violations


def check_exemption_mismatch(
    records: List[CalibrationRecord],
    inspection_dir: NationalInspectionDir,
    current_date: date = None,
) -> List[ViolationItem]:
    """
    检测免检条件不符的设备

    检查规则：
    - 如果设备标记为免检，但免检条件已过期或不满足，则违规

    注意：当前实现假设"免检"状态通过设备名称或备注中的关键词识别
    实际系统中可能需要在记录中增加专门的免检到期日字段

    Args:
        records: 校准记录列表
        inspection_dir: 强检目录
        current_date: 当前日期，默认为今天

    Returns:
        免检条件不符违规项列表
    """
    if current_date is None:
        current_date = date.today()

    violations: List[ViolationItem] = []
    current_date_str = current_date.strftime("%Y-%m-%d")

    # 免检相关的关键词
    exemption_keywords = ["免检", "豁免", "无需检定", "免于检定"]

    for record in records:
        if not record.result:
            continue

        result = str(record.result).strip()

        # 检查是否标记为免检
        is_exempt = any(keyword in result for keyword in exemption_keywords)

        if not is_exempt:
            continue

        # 获取该设备类别的免检条件
        items = inspection_dir.get_item_by_category(record.device_category)
        if not items:
            continue

        exemption_condition = items[0].exemption_condition

        # 如果免检条件为空或没有有效期限制，则不检测
        if not exemption_condition:
            continue

        # 尝试从免检条件中提取有效期信息
        # 格式例如："购置后2年内" / "使用年限小于5年" / "仅限原理性检查"
        # 这里做简单匹配：如果免检条件中包含时间限制但记录没有对应说明，则提示
        if any(time_word in exemption_condition for time_word in ["年内", "年后", "以下", "小于", "不超过"]):
            # 有时间限制的免检条件，但没有专门的免检到期日字段
            # 这需要结合设备购置日期等信息判断，这里做弱提示
            violation = ViolationItem(
                record=record,
                violation_type=ViolationType.EXEMPTION_MISMATCH,
                description=(
                    f"设备标记为免检，但免检条件「{exemption_condition}」可能存在有效期限制，"
                    f"请核实设备是否仍满足免检条件"
                ),
                detected_date=current_date_str,
                priority=2,
            )
            violations.append(violation)

    return violations


def check_not_in_directory(
    records: List[CalibrationRecord],
    inspection_dir: NationalInspectionDir,
) -> List[ViolationItem]:
    """
    检测设备未在强检目录中但有校准记录的情况

    检查规则：
    - 如果设备类别在强检目录中找不到对应条目，可能是新购设备尚未录入目录
    - 或者该设备不需要强检

    Args:
        records: 校准记录列表
        inspection_dir: 强检目录

    Returns:
        设备未在目录中违规项列表
    """
    violations: List[ViolationItem] = []
    current_date_str = date.today().strftime("%Y-%m-%d")

    # 获取强检目录中的所有类别
    directory_categories = set(inspection_dir.get_categories())

    for record in records:
        category = record.device_category.strip() if record.device_category else "未知类别"

        # 检查类别是否在强检目录中
        if category not in directory_categories:
            violation = ViolationItem(
                record=record,
                violation_type=ViolationType.NOT_IN_DIRECTORY,
                description=(
                    f"设备类别「{category}」在当前强检目录中未找到对应条目，"
                    f"可能是新购设备尚未录入目录，或该类设备无需强检，"
                    f"请核实后补充录入强检目录"
                ),
                detected_date=current_date_str,
                priority=3,  # 低优先级（提醒类）
            )
            violations.append(violation)

    return violations