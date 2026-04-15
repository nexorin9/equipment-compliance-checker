"""医疗设备强检合规自检与漏项预警系统 - 主程序入口

支持直接运行: python -m src.main
"""

import sys
import traceback


def main():
    """主程序入口，处理全局异常"""
    try:
        from .cli import cli
        cli()
    except KeyboardInterrupt:
        print("\n\n操作已取消。")
        sys.exit(0)
    except FileNotFoundError as e:
        print(f"错误: 文件不存在 - {e}")
        sys.exit(1)
    except PermissionError as e:
        print(f"错误: 权限不足 - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()