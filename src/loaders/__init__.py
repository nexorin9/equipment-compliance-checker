"""数据加载器模块"""

from pathlib import Path

from .calibration_loader import (
    load_calibration_records_from_csv,
    load_calibration_records_from_excel,
    load_calibration_records_from_json,
    CalibrationLoadError,
)
from .directory_loader import load_national_inspection_dir
from ..models import CalibrationLog


class UnsupportedFileTypeError(ValueError):
    """不支持的文件类型"""
    pass


def load_calibration_records(file_path: str) -> CalibrationLog:
    """
    统一数据加载接口，根据文件扩展名自动选择加载器

    Args:
        file_path: 校准记录文件路径

    Returns:
        CalibrationLog: 校准记录集合

    Raises:
        FileNotFoundError: 文件不存在
        UnsupportedFileTypeError: 不支持的文件类型
        CalibrationLoadError: 加载错误
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    suffix = path.suffix.lower()

    if suffix == ".csv":
        return load_calibration_records_from_csv(file_path)
    elif suffix == ".json":
        return load_calibration_records_from_json(file_path)
    elif suffix in [".xlsx", ".xls"]:
        return load_calibration_records_from_excel(file_path)
    else:
        raise UnsupportedFileTypeError(
            f"不支持的文件类型: {suffix}，仅支持 .csv, .json, .xlsx, .xls"
        )


__all__ = [
    "load_national_inspection_dir",
    "load_calibration_records",
    "load_calibration_records_from_csv",
    "load_calibration_records_from_json",
    "load_calibration_records_from_excel",
    "CalibrationLoadError",
    "UnsupportedFileTypeError",
]