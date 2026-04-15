"""项目配置"""
import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 默认数据目录
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"

# 默认强检目录路径
DEFAULT_INSPECTION_DIR_PATH = DEFAULT_DATA_DIR / "national_inspection_dir_sample.json"

# 默认校准记录路径（按优先级尝试）
DEFAULT_CALIBRATION_PATHS = [
    DEFAULT_DATA_DIR / "calibration_records_sample.csv",
    DEFAULT_DATA_DIR / "calibration_records_sample.json",
    DEFAULT_DATA_DIR / "calibration_records_sample.xlsx",
]

# 默认输出目录
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"

# 报告模板目录
TEMPLATES_DIR = PROJECT_ROOT / "templates"

# 编码配置
DEFAULT_ENCODING = "utf-8"
FALLBACK_ENCODINGS = ["utf-8", "gbk", "gb2312", "latin1"]
