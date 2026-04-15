"""校准记录加载器"""

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from ..models import CalibrationLog, CalibrationRecord


class CalibrationLoadError(Exception):
    """校准记录加载错误"""
    pass


def load_calibration_records_from_csv(
    csv_path: str,
    encoding: str = "utf-8"
) -> CalibrationLog:
    """
    从CSV文件加载校准记录

    Args:
        csv_path: CSV文件路径
        encoding: 文件编码，默认utf-8

    Returns:
        CalibrationLog: 校准记录集合

    Raises:
        CalibrationLoadError: 文件不存在或格式错误
    """
    path = Path(csv_path)

    # 检查文件是否存在
    if not path.exists():
        raise CalibrationLoadError(f"校准记录文件不存在: {csv_path}")

    # 尝试读取文件，处理编码问题
    content = None
    for enc in [encoding, "utf-8", "gbk", "gb2312"]:
        try:
            with open(path, "r", encoding=enc) as f:
                content = f.read()
            break
        except UnicodeDecodeError:
            continue

    if content is None:
        raise CalibrationLoadError(f"无法读取文件，尝试了 utf-8, gbk, gb2312 编码")

    # 解析CSV
    try:
        lines = [line for line in content.strip().split("\n") if line.strip()]
        if not lines:
            raise CalibrationLoadError("CSV文件为空")

        # 解析表头
        reader = csv.DictReader(lines)
        headers = reader.fieldnames
        if not headers:
            raise CalibrationLoadError("CSV文件缺少表头")

        # 标准化表头（去除空格）
        header_map = {h.strip(): h for h in headers}

        # 定义字段映射（支持多种表头命名）
        field_mappings = {
            "record_id": ["record_id", "记录ID", "记录id", "id"],
            "device_no": ["device_no", "设备编号", "设备id", "编号"],
            "device_name": ["device_name", "设备名称", "名称", "名称"],
            "device_category": ["device_category", "设备类别", "类别"],
            "model": ["model", "型号", "设备型号"],
            "last_calibration_date": ["last_calibration_date", "上次校准日期", "校准日期", "last_date"],
            "calibration_org": ["calibration_org", "校准机构", "机构"],
            "result": ["result", "检定结论", "结论", "结果"],
            "next_due_date": ["next_due_date", "下次校准到期日", "到期日", "next_date"],
        }

        def get_field(row: dict, field_name: str) -> Optional[str]:
            """根据字段名从行数据中获取值"""
            possible_keys = field_mappings.get(field_name, [field_name])
            for key in possible_keys:
                # 尝试标准化后的表头
                if key in header_map:
                    original_key = header_map[key]
                    return row.get(original_key, "").strip()
                # 尝试原始表头
                for h in headers:
                    if h.strip() == key or h == key:
                        return row.get(h, "").strip()
            return None

        # 解析每条记录
        records: List[CalibrationRecord] = []
        for idx, row in enumerate(reader):
            # 生成record_id（如果缺失）
            record_id = get_field(row, "record_id")
            if not record_id:
                record_id = f"AUTO_{idx + 1:04d}"

            # 获取设备编号
            device_no = get_field(row, "device_no")
            if not device_no:
                device_no = f"UNKNOWN_{idx + 1:04d}"

            # 获取设备名称
            device_name = get_field(row, "device_name") or ""

            # 获取设备类别
            device_category = get_field(row, "device_category") or "未知类别"

            # 创建校准记录
            record = CalibrationRecord(
                record_id=record_id,
                device_no=device_no,
                device_name=device_name,
                device_category=device_category,
                model=get_field(row, "model"),
                last_calibration_date=get_field(row, "last_calibration_date"),
                calibration_org=get_field(row, "calibration_org"),
                result=get_field(row, "result"),
                next_due_date=get_field(row, "next_due_date"),
            )
            records.append(record)

        return CalibrationLog(records=records)

    except csv.Error as e:
        raise CalibrationLoadError(f"CSV解析错误: {e}")
    except Exception as e:
        raise CalibrationLoadError(f"加载校准记录失败: {e}")


def load_calibration_records_from_json(json_path: str) -> CalibrationLog:
    """
    从JSON文件加载校准记录

    Args:
        json_path: JSON文件路径

    Returns:
        CalibrationLog: 校准记录集合

    Raises:
        CalibrationLoadError: 文件不存在或格式错误
    """
    path = Path(json_path)

    # 检查文件是否存在
    if not path.exists():
        raise CalibrationLoadError(f"校准记录文件不存在: {json_path}")

    # 读取并解析JSON
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise CalibrationLoadError(f"JSON解析错误: {e}")
    except Exception as e:
        raise CalibrationLoadError(f"读取JSON文件失败: {e}")

    # 支持两种格式：{"records": [...]} 或直接是 [...]
    records_data = None
    if isinstance(data, dict):
        if "records" in data:
            records_data = data["records"]
        elif "calibration_records" in data:
            records_data = data["calibration_records"]
        elif "items" in data:
            records_data = data["items"]
        else:
            raise CalibrationLoadError(
                "JSON格式不支持，应包含 'records'、'calibration_records' 或 'items' 字段"
            )
    elif isinstance(data, list):
        records_data = data
    else:
        raise CalibrationLoadError("JSON根对象应是字典或列表")

    if not records_data:
        raise CalibrationLoadError("校准记录列表为空")

    # 字段映射（与CSV保持一致）
    field_mappings = {
        "record_id": ["record_id", "记录ID", "记录id", "id"],
        "device_no": ["device_no", "设备编号", "设备id", "编号"],
        "device_name": ["device_name", "设备名称", "名称"],
        "device_category": ["device_category", "设备类别", "类别"],
        "model": ["model", "型号", "设备型号"],
        "last_calibration_date": [
            "last_calibration_date",
            "上次校准日期",
            "校准日期",
            "last_date",
        ],
        "calibration_org": ["calibration_org", "校准机构", "机构"],
        "result": ["result", "检定结论", "结论", "结果"],
        "next_due_date": ["next_due_date", "下次校准到期日", "到期日", "next_date"],
    }

    def get_field(row: dict, field_name: str) -> Optional[str]:
        """根据字段名从行数据中获取值"""
        possible_keys = field_mappings.get(field_name, [field_name])
        for key in possible_keys:
            if key in row:
                val = row[key]
                return str(val) if val is not None else None
        # 尝试不区分大小写匹配
        lower_key = field_name.lower()
        for k, v in row.items():
            if k.lower() == lower_key:
                return str(v) if v is not None else None
        return None

    # 解析每条记录
    records: List[CalibrationRecord] = []
    for idx, item in enumerate(records_data):
        if not isinstance(item, dict):
            raise CalibrationLoadError(f"第{idx + 1}条记录格式错误，应为字典")

        # 生成record_id（如果缺失）
        record_id = get_field(item, "record_id")
        if not record_id:
            record_id = f"AUTO_{idx + 1:04d}"

        # 获取设备编号
        device_no = get_field(item, "device_no")
        if not device_no:
            device_no = f"UNKNOWN_{idx + 1:04d}"

        # 获取设备名称
        device_name = get_field(item, "device_name") or ""

        # 获取设备类别
        device_category = get_field(item, "device_category") or "未知类别"

        # 创建校准记录
        record = CalibrationRecord(
            record_id=record_id,
            device_no=device_no,
            device_name=device_name,
            device_category=device_category,
            model=get_field(item, "model"),
            last_calibration_date=get_field(item, "last_calibration_date"),
            calibration_org=get_field(item, "calibration_org"),
            result=get_field(item, "result"),
            next_due_date=get_field(item, "next_due_date"),
        )
        records.append(record)

    return CalibrationLog(records=records)


def load_calibration_records_from_excel(xlsx_path: str) -> CalibrationLog:
    """
    从Excel文件加载校准记录

    Args:
        xlsx_path: Excel文件路径

    Returns:
        CalibrationLog: 校准记录集合

    Raises:
        CalibrationLoadError: 文件不存在或格式错误
    """
    path = Path(xlsx_path)

    # 检查文件是否存在
    if not path.exists():
        raise CalibrationLoadError(f"校准记录文件不存在: {xlsx_path}")

    # 检查文件扩展名
    if path.suffix.lower() not in [".xlsx", ".xls"]:
        raise CalibrationLoadError(f"不支持的文件类型: {path.suffix}，仅支持 .xlsx 和 .xls")

    # 导入openpyxl（延迟导入以便在其他加载器不依赖它时仍能工作）
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise CalibrationLoadError("请安装 openpyxl: pip install openpyxl")

    # 读取Excel文件
    try:
        wb = load_workbook(path, data_only=True)
    except Exception as e:
        raise CalibrationLoadError(f"无法打开Excel文件: {e}")

    # 默认读取第一个sheet
    sheet_name = wb.sheetnames[0] if wb.sheetnames else None
    if not sheet_name:
        raise CalibrationLoadError("Excel文件中没有工作表")

    ws = wb[sheet_name]

    # 获取表头（第一行）
    try:
        headers = []
        for cell in ws[1]:
            headers.append(cell.value)
    except Exception as e:
        raise CalibrationLoadError(f"读取表头失败: {e}")

    if not headers:
        raise CalibrationLoadError("Excel文件表头为空")

    # 构建表头索引映射
    header_map = {str(h).strip() if h else f"col_{i}": i for i, h in enumerate(headers)}

    # 定义字段映射（支持多种表头命名）
    field_mappings = {
        "record_id": ["record_id", "记录ID", "记录id", "id"],
        "device_no": ["device_no", "设备编号", "设备id", "编号"],
        "device_name": ["device_name", "设备名称", "名称"],
        "device_category": ["device_category", "设备类别", "类别"],
        "model": ["model", "型号", "设备型号"],
        "last_calibration_date": [
            "last_calibration_date",
            "上次校准日期",
            "校准日期",
            "last_date",
        ],
        "calibration_org": ["calibration_org", "校准机构", "机构"],
        "result": ["result", "检定结论", "结论", "结果"],
        "next_due_date": ["next_due_date", "下次校准到期日", "到期日", "next_date"],
    }

    def get_field(row_idx: int, row_data: tuple, field_name: str) -> Optional[str]:
        """根据字段名从行数据中获取值"""
        possible_keys = field_mappings.get(field_name, [field_name])
        for key in possible_keys:
            if key in header_map:
                col_idx = header_map[key]
                if col_idx < len(row_data):
                    val = row_data[col_idx]
                    if val is None:
                        return None
                    # 处理日期类型
                    if isinstance(val, (datetime,)):
                        return val.strftime("%Y-%m-%d")
                    return str(val).strip()
        return None

    # 解析每条记录（从第二行开始）
    records: List[CalibrationRecord] = []
    for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True)):
        # 跳过空行
        if not any(cell is not None for cell in row):
            continue

        row_idx = idx + 2  # 行号从2开始（表头是第1行）

        # 生成record_id（如果缺失）
        record_id = get_field(row_idx, row, "record_id")
        if not record_id:
            record_id = f"AUTO_{row_idx:04d}"

        # 获取设备编号
        device_no = get_field(row_idx, row, "device_no")
        if not device_no:
            device_no = f"UNKNOWN_{row_idx:04d}"

        # 获取设备名称
        device_name = get_field(row_idx, row, "device_name") or ""

        # 获取设备类别
        device_category = get_field(row_idx, row, "device_category") or "未知类别"

        # 创建校准记录
        record = CalibrationRecord(
            record_id=record_id,
            device_no=device_no,
            device_name=device_name,
            device_category=device_category,
            model=get_field(row_idx, row, "model"),
            last_calibration_date=get_field(row_idx, row, "last_calibration_date"),
            calibration_org=get_field(row_idx, row, "calibration_org"),
            result=get_field(row_idx, row, "result"),
            next_due_date=get_field(row_idx, row, "next_due_date"),
        )
        records.append(record)

    if not records:
        raise CalibrationLoadError("Excel文件中没有找到有效的校准记录")

    wb.close()
    return CalibrationLog(records=records)
