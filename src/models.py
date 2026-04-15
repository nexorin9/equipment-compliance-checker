"""医疗设备强检合规数据模型"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class DeviceCategory(str, Enum):
    """设备类别枚举"""
    ECG = "心电图机"
    MONITOR = "监护仪"
    VENTILATOR = "呼吸机"
    INFUSION_PUMP = "输液泵"
    XRAY = "X光机"
    CT = "CT"
    MRI = "MRI"
    ULTRASOUND = "超声"
    BIOCHEMISTRY_ANALYZER = "生化分析仪"
    HEMATOLOGY_ANALYZER = "血细胞计数器"
    UNKNOWN = "未知类别"


@dataclass
class InspectionItem:
    """单个强检项目"""
    device_category: str  # 设备类别
    item_name: str  # 强检项目名称
    inspection_standard: str  # 检定依据/标准
    check_period_days: int  # 检定周期（天）
    exemption_condition: Optional[str] = None  # 免检条件
    notes: Optional[str] = None  # 备注


@dataclass
class NationalInspectionDir:
    """强检目录集合"""
    items: List[InspectionItem] = field(default_factory=list)

    def get_item_by_category(self, category: str) -> List[InspectionItem]:
        """根据设备类别查找强检项目"""
        return [item for item in self.items if item.device_category == category]

    def get_categories(self) -> List[str]:
        """获取所有设备类别"""
        return list(set(item.device_category for item in self.items))


@dataclass
class CalibrationStatus(Enum):
    """校准状态枚举"""
    QUALIFIED = "合格"
    UNQUALIFIED = "不合格"
    PENDING = "待检"
    SCRAPPED = "报废"


@dataclass
class CalibrationRecord:
    """单条校准记录"""
    record_id: str  # 记录ID
    device_no: str  # 设备编号
    device_name: str  # 设备名称
    device_category: str  # 设备类别
    model: Optional[str] = None  # 型号
    last_calibration_date: Optional[str] = None  # 上次校准日期
    calibration_org: Optional[str] = None  # 校准机构
    result: Optional[str] = None  # 检定结论
    next_due_date: Optional[str] = None  # 下次校准到期日


@dataclass
class CalibrationLog:
    """校准记录集合"""
    records: List[CalibrationRecord] = field(default_factory=list)


@dataclass
class ViolationType(Enum):
    """违规类型枚举"""
    OVERDUE = "漏检"  # 超期未检
    UNQUALIFIED_IN_USE = "不合格在用"
    EXEMPTION_MISMATCH = "免检条件不符"
    NOT_IN_DIRECTORY = "设备未在目录中"


@dataclass
class ViolationItem:
    """违规项"""
    record: CalibrationRecord  # 对应的校准记录
    violation_type: ViolationType  # 违规类型
    description: str  # 违规描述
    detected_date: str  # 检测日期
    priority: int = 2  # 优先级 1-3，1最高

    def to_dict(self) -> dict:
        """转换为字典便于导出"""
        return {
            "设备编号": self.record.device_no,
            "设备名称": self.record.device_name,
            "设备类别": self.record.device_category,
            "违规类型": self.violation_type.value,
            "违规描述": self.description,
            "优先级": self.priority,
            "检测日期": self.detected_date
        }


@dataclass
class ComplianceCheckResult:
    """合规检查结果"""
    total_records: int  # 总记录数
    violations: List[ViolationItem] = field(default_factory=list)
    summary: dict = field(default_factory=dict)  # 统计摘要

    def get_violations_by_priority(self, priority: int) -> List[ViolationItem]:
        """按优先级筛选违规项"""
        return [v for v in self.violations if v.priority == priority]

    def get_violations_by_type(self, vtype: ViolationType) -> List[ViolationItem]:
        """按类型筛选违规项"""
        return [v for v in self.violations if v.violation_type == vtype]

    def get_violations_by_category(self, category: str) -> List[ViolationItem]:
        """按设备类别筛选违规项"""
        return [v for v in self.violations if v.record.device_category == category]
