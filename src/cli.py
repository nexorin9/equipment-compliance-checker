"""医疗设备强检合规检查 CLI 工具

命令行接口，支持批处理模式和交互式模式。
"""

import os
import sys
from datetime import date, datetime
from pathlib import Path

import click

from .config import DEFAULT_OUTPUT_DIR
from .engine.compliance_engine import ComplianceEngine
from .loaders import load_calibration_records, load_national_inspection_dir
from .models import ViolationType
from .reports.csv_exporter import export_violations_to_csv, export_summary_to_csv
from .reports.html_generator import generate_html_report


# CLI 选项默认值
DEFAULT_INSPECTION_DIR = None  # 必填
DEFAULT_CALIBRATION_FILE = None  # 必填
DEFAULT_FORMAT = None  # 自动检测
DEFAULT_REPORT_TYPE = "detail"  # detail 或 summary
VERBOSE = False


def echo_info(msg: str):
    """输出信息消息（verbose模式或非verbose都输出）"""
    click.echo(msg)


def echo_verbose(msg: str):
    """输出详细信息（仅verbose模式）"""
    if VERBOSE:
        click.echo(f"  [VERBOSE] {msg}")


def echo_error(msg: str):
    """输出错误消息"""
    click.secho(f"错误: {msg}", fg="red", err=True)


def echo_success(msg: str):
    """输出成功消息"""
    click.secho(msg, fg="green")


def echo_warning(msg: str):
    """输出警告消息"""
    click.secho(f"警告: {msg}", fg="yellow")


def print_summary(result, current_date: date):
    """打印检查结果摘要"""
    compliance_rate = 0.0
    if result.total_records > 0:
        compliant_count = result.total_records - result.summary.get("违规总数", 0)
        compliance_rate = round(compliant_count / result.total_records * 100, 2)

    echo_info("")
    echo_info("=" * 50)
    echo_info("医疗设备强检合规检查报告")
    echo_info("=" * 50)
    echo_info(f"检查日期: {current_date.strftime('%Y-%m-%d')}")
    echo_info(f"设备总数: {result.total_records}")
    echo_info(f"违规总数: {result.summary.get('违规总数', 0)}")
    echo_info(f"  - 漏检: {result.summary.get('漏检数', 0)}")
    echo_info(f"  - 不合格在用: {result.summary.get('不合格在用数', 0)}")
    echo_info(f"  - 免检条件不符: {result.summary.get('免检条件不符数', 0)}")
    echo_info(f"  - 设备未在目录中: {result.summary.get('设备未在目录中数', 0)}")
    echo_info(f"高优先级违规: {result.summary.get('高优先级违规数', 0)}")
    echo_info(f"中优先级违规: {result.summary.get('中优先级违规数', 0)}")
    echo_info(f"低优先级违规: {result.summary.get('低优先级违规数', 0)}")
    echo_info("-" * 50)

    # 根据合规率显示不同颜色
    if compliance_rate >= 90:
        color = "green"
    elif compliance_rate >= 70:
        color = "yellow"
    else:
        color = "red"

    click.echo(f"合规率: ", nl=False)
    click.secho(f"{compliance_rate}%", fg=color)
    echo_info("=" * 50)


def get_output_filename(prefix: str, extension: str, output_dir: str) -> str:
    """生成输出文件名（带时间戳）"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(output_dir, f"{prefix}_{timestamp}.{extension}")


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """医疗设备强检合规自检与漏项预警系统

    将医疗设备强检目录与实际校准记录自动比对，检测漏检/过期设备，
    按设备类别输出待补检清单，辅助设备科在检查前主动整改。
    """
    pass


@cli.command("check")
@click.option(
    "--inspection-dir",
    "-i",
    type=click.Path(exists=True),
    required=True,
    help="强检目录JSON文件路径（必填）",
)
@click.option(
    "--calibration-file",
    "-c",
    type=click.Path(exists=True),
    required=True,
    help="校准记录文件路径（必填，支持 CSV/JSON/Excel）",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["csv", "json", "excel", "auto"], case_sensitive=False),
    default="auto",
    help="校准记录文件格式（自动检测时可不指定）",
)
@click.option(
    "--output-dir",
    "-o",
    type=click.Path(),
    default=str(DEFAULT_OUTPUT_DIR),
    help=f"输出目录（默认: {DEFAULT_OUTPUT_DIR}）",
)
@click.option(
    "--date",
    "-d",
    type=click.DateTime(formats=["%Y-%m-%d"]),
    default=None,
    help="检查日期（默认: 今天），格式: YYYY-MM-DD",
)
@click.option(
    "--report-type",
    "-r",
    type=click.Choice(["detail", "summary"], case_sensitive=False),
    default="detail",
    help="报告类型: detail（详细）或 summary（摘要）",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="显示详细执行信息",
)
def check(
    inspection_dir: str,
    calibration_file: str,
    format: str,
    output_dir: str,
    date: datetime,
    report_type: str,
    verbose: bool,
):
    """执行强检合规检查

    示例:
        python -m src.cli check -i data/national_inspection_dir_sample.json \\
            -c data/calibration_records_sample.csv -o output
    """
    global VERBOSE
    VERBOSE = verbose

    try:
        # 确定检查日期
        if date is None:
            current_date = datetime.today().date()
        else:
            current_date = date.date()

        echo_info(f"开始强检合规检查...")
        echo_verbose(f"强检目录: {inspection_dir}")
        echo_verbose(f"校准记录: {calibration_file}")
        echo_verbose(f"检查日期: {current_date}")
        echo_verbose(f"输出目录: {output_dir}")
        echo_verbose(f"报告类型: {report_type}")

        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        echo_verbose(f"输出目录已创建/确认存在: {output_dir}")

        # 加载强检目录
        echo_info("加载强检目录...")
        try:
            inspection_dir_obj = load_national_inspection_dir(inspection_dir)
            echo_verbose(f"成功加载强检目录，包含 {len(inspection_dir_obj.items)} 个强检项目")
        except FileNotFoundError:
            echo_error(f"强检目录文件不存在: {inspection_dir}")
            sys.exit(1)
        except Exception as e:
            echo_error(f"加载强检目录失败: {e}")
            sys.exit(1)

        # 加载校准记录
        echo_info("加载校准记录...")
        try:
            calibration_log = load_calibration_records(calibration_file)
            echo_verbose(f"成功加载 {len(calibration_log.records)} 条校准记录")
        except FileNotFoundError:
            echo_error(f"校准记录文件不存在: {calibration_file}")
            sys.exit(1)
        except Exception as e:
            echo_error(f"加载校准记录失败: {e}")
            sys.exit(1)

        # 执行合规检查
        echo_info("执行合规检查...")
        engine = ComplianceEngine()
        result = engine.run_check(calibration_log, inspection_dir_obj, current_date)
        echo_verbose(f"检查完成，发现 {len(result.violations)} 个违规项")

        # 生成报告
        echo_info("生成报告...")

        # HTML 报告
        html_output = get_output_filename("compliance_report", "html", output_dir)
        try:
            generate_html_report(result, html_output, current_date)
            echo_verbose(f"HTML 报告已生成: {html_output}")
        except Exception as e:
            echo_warning(f"生成 HTML 报告失败: {e}")

        # CSV 违规详情
        csv_output = get_output_filename("violations", "csv", output_dir)
        try:
            export_violations_to_csv(result, csv_output)
            echo_verbose(f"CSV 违规详情已导出: {csv_output}")
        except Exception as e:
            echo_warning(f"导出 CSV 违规详情失败: {e}")

        # CSV 汇总
        summary_output = get_output_filename("summary", "csv", output_dir)
        try:
            export_summary_to_csv(result, summary_output)
            echo_verbose(f"CSV 汇总已导出: {summary_output}")
        except Exception as e:
            echo_warning(f"导出 CSV 汇总失败: {e}")

        # 打印摘要
        print_summary(result, current_date)

        # 输出报告路径
        echo_info("")
        echo_success("检查完成！报告文件:")
        click.echo(f"  HTML 报告: {html_output}")
        click.echo(f"  CSV 违规详情: {csv_output}")
        click.echo(f"  CSV 汇总: {summary_output}")

    except Exception as e:
        echo_error(f"检查过程发生异常: {e}")
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command("interactive")
def interactive():
    """交互式模式 - 引导用户逐步输入配置"""
    echo_info("")
    echo_info("=" * 50)
    echo_info("医疗设备强检合规检查 - 交互式模式")
    echo_info("=" * 50)
    echo_info("")

    # 引导输入强检目录
    inspection_dir = None
    while inspection_dir is None:
        path = click.prompt(
            "请输入强检目录JSON文件路径",
            default="data/national_inspection_dir_sample.json",
        )
        if os.path.exists(path):
            inspection_dir = path
        else:
            echo_warning(f"文件不存在: {path}")
            if not click.confirm("是否重新输入?"):
                echo_info("已取消")
                sys.exit(0)

    # 引导输入校准记录
    calibration_file = None
    while calibration_file is None:
        path = click.prompt(
            "请输入校准记录文件路径",
            default="data/calibration_records_sample.csv",
        )
        if os.path.exists(path):
            calibration_file = path
        else:
            echo_warning(f"文件不存在: {path}")
            if not click.confirm("是否重新输入?"):
                echo_info("已取消")
                sys.exit(0)

    # 引导选择输出目录
    output_dir = click.prompt(
        "请输入输出目录",
        default="output",
    )

    # 引导选择日期
    use_today = click.confirm("是否使用今天作为检查日期?", default=True)
    if use_today:
        current_date = date.today()
    else:
        date_str = click.prompt("请输入检查日期 (YYYY-MM-DD)", default=date.today().strftime("%Y-%m-%d"))
        try:
            current_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            echo_warning("日期格式错误，将使用今天作为检查日期")
            current_date = date.today()

    # 引导选择报告类型
    report_type = click.prompt(
        "请选择报告类型",
        type=click.Choice(["detail", "summary"], case_sensitive=False),
        default="detail",
    )

    # 确认执行
    echo_info("")
    echo_info("配置摘要:")
    echo_info(f"  强检目录: {inspection_dir}")
    echo_info(f"  校准记录: {calibration_file}")
    echo_info(f"  输出目录: {output_dir}")
    echo_info(f"  检查日期: {current_date}")
    echo_info(f"  报告类型: {report_type}")
    echo_info("")

    if not click.confirm("是否开始检查?"):
        echo_info("已取消")
        sys.exit(0)

    # 执行检查
    ctx = click.get_current_context()
    ctx.invoke(
        check,
        inspection_dir=inspection_dir,
        calibration_file=calibration_file,
        format="auto",
        output_dir=output_dir,
        date=current_date,
        report_type=report_type,
        verbose=False,
    )


if __name__ == "__main__":
    cli()