"""HTML 报告生成器

将合规检查结果渲染为带样式的 HTML 页面，包含违规汇总表格、
按设备类别分类的详情、可视化统计图表（ECharts 饼图）。
"""

import os
from datetime import date
from typing import List, Dict, Any

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from ..models import ComplianceCheckResult, ViolationItem, ViolationType


def _get_priority_label(priority: int) -> str:
    """获取优先级标签"""
    labels = {1: "高", 2: "中", 3: "低"}
    return labels.get(priority, "未知")


def _get_priority_class(priority: int) -> str:
    """获取优先级 CSS 类名"""
    classes = {1: "priority-high", 2: "priority-medium", 3: "priority-low"}
    return classes.get(priority, "")


def _group_violations_by_category(
    violations: List[ViolationItem],
) -> Dict[str, List[ViolationItem]]:
    """按设备类别分组违规项"""
    grouped: Dict[str, List[ViolationItem]] = {}
    for v in violations:
        category = v.record.device_category
        if category not in grouped:
            grouped[category] = []
        grouped[category].append(v)
    return grouped


def _group_violations_by_type(
    violations: List[ViolationItem],
) -> Dict[str, List[ViolationItem]]:
    """按违规类型分组违规项"""
    grouped: Dict[str, List[ViolationItem]] = {}
    for v in violations:
        vtype = v.violation_type.value
        if vtype not in grouped:
            grouped[vtype] = []
        grouped[vtype].append(v)
    return grouped


def _build_echarts_pie_data(summary: Dict[str, int]) -> List[Dict[str, Any]]:
    """构建 ECharts 饼图数据"""
    data = [
        {"name": "漏检", "value": summary.get("漏检数", 0)},
        {"name": "不合格在用", "value": summary.get("不合格在用数", 0)},
        {"name": "免检条件不符", "value": summary.get("免检条件不符数", 0)},
        {"name": "设备未在目录中", "value": summary.get("设备未在目录中数", 0)},
    ]
    return data


def _build_echarts_category_data(
    grouped: Dict[str, List[ViolationItem]],
) -> List[Dict[str, Any]]:
    """构建按类别统计的柱状图数据"""
    data = []
    for category, items in sorted(grouped.items()):
        data.append({"name": category, "value": len(items)})
    return data


def _build_echarts_priority_data(summary: Dict[str, int]) -> List[Dict[str, Any]]:
    """构建按优先级统计的数据"""
    data = [
        {"name": "高优先级", "value": summary.get("高优先级违规数", 0)},
        {"name": "中优先级", "value": summary.get("中优先级违规数", 0)},
        {"name": "低优先级", "value": summary.get("低优先级违规数", 0)},
    ]
    return data


def generate_html_report(
    result: ComplianceCheckResult,
    output_path: str,
    current_date: date = None,
    template_path: str = None,
) -> str:
    """
    生成 HTML 报告

    Args:
        result: 合规检查结果
        output_path: 输出文件路径
        current_date: 检查日期，默认为今天
        template_path: 自定义模板路径，默认使用内置模板

    Returns:
        输出文件的绝对路径
    """
    if current_date is None:
        current_date = date.today()

    current_date_str = current_date.strftime("%Y-%m-%d")

    # 计算合规率
    compliance_rate = 0.0
    if result.total_records > 0:
        compliant_count = result.total_records - result.summary.get("违规总数", 0)
        compliance_rate = round(compliant_count / result.total_records * 100, 2)

    # 分组数据
    grouped_by_category = _group_violations_by_category(result.violations)
    grouped_by_type = _group_violations_by_type(result.violations)

    # ECharts 数据
    pie_data = _build_echarts_pie_data(result.summary)
    category_data = _build_echarts_category_data(grouped_by_category)
    priority_data = _build_echarts_priority_data(result.summary)

    # 准备模板上下文
    context = {
        "current_date": current_date_str,
        "total_records": result.total_records,
        "violations": result.violations,
        "summary": result.summary,
        "compliance_rate": compliance_rate,
        "grouped_by_category": grouped_by_category,
        "grouped_by_type": grouped_by_type,
        "pie_data": pie_data,
        "category_data": category_data,
        "priority_data": priority_data,
        "get_priority_label": _get_priority_label,
        "get_priority_class": _get_priority_class,
    }

    # 确定模板路径
    if template_path is None:
        # 使用项目内置模板
        template_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "templates",
        )
        if not os.path.exists(template_dir):
            template_dir = os.path.join(os.path.dirname(__file__), "..", "templates")
        env = Environment(loader=FileSystemLoader(template_dir))
        try:
            template = env.get_template("report_template.html")
        except TemplateNotFound:
            # 如果模板文件不存在，使用内联模板
            template = env.from_string(_get_inline_template())
    else:
        template_dir = os.path.dirname(template_path)
        template_name = os.path.basename(template_path)
        env = Environment(loader=FileSystemLoader(template_dir))
        template = env.get_template(template_name)

    # 渲染 HTML
    html_content = template.render(**context)

    # 确保输出目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    # 写入文件
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    return output_path


def _get_inline_template() -> str:
    """获取内联模板（当模板文件不存在时使用）"""
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>医疗设备强检合规检查报告</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: "Microsoft YaHei", "PingFang SC", sans-serif; background: #f5f7fa; color: #333; line-height: 1.6; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { background: linear-gradient(135deg, #1890ff, #096dd9); color: white; padding: 30px; border-radius: 8px; margin-bottom: 20px; text-align: center; }
        .header h1 { font-size: 28px; margin-bottom: 10px; }
        .header .date { opacity: 0.9; font-size: 14px; }
        .summary-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px; }
        .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); text-align: center; }
        .card .number { font-size: 36px; font-weight: bold; color: #1890ff; }
        .card .number.danger { color: #ff4d4f; }
        .card .number.warning { color: #faad14; }
        .card .label { color: #666; font-size: 14px; margin-top: 5px; }
        .card.rate .number { color: {{ 'green' if compliance_rate >= 90 else 'orange' if compliance_rate >= 70 else 'red' }}; }
        .charts-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; margin-bottom: 20px; }
        .chart-card { background: white; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); padding: 20px; }
        .chart-card h3 { font-size: 16px; color: #333; margin-bottom: 15px; border-left: 4px solid #1890ff; padding-left: 10px; }
        .chart { height: 300px; }
        .section { background: white; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 20px; overflow: hidden; }
        .section-header { background: #fafafa; padding: 15px 20px; border-bottom: 1px solid #eee; }
        .section-header h2 { font-size: 18px; color: #333; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px 15px; text-align: left; border-bottom: 1px solid #eee; }
        th { background: #fafafa; font-weight: 600; color: #333; font-size: 14px; }
        td { font-size: 14px; }
        tr:hover { background: #f5f7fa; }
        .priority-high { color: #ff4d4f; font-weight: bold; }
        .priority-medium { color: #faad14; font-weight: bold; }
        .priority-low { color: #52c41a; }
        .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; }
        .badge-high { background: #fff1f0; color: #ff4d4f; }
        .badge-medium { background: #fffbe6; color: #faad14; }
        .badge-low { background: #f6ffed; color: #52c41a; }
        .empty-state { text-align: center; padding: 60px 20px; color: #999; }
        .empty-state .icon { font-size: 48px; margin-bottom: 15px; }
        .footer { text-align: center; padding: 20px; color: #999; font-size: 12px; }
        @media (max-width: 768px) { .charts-grid { grid-template-columns: 1fr; } table { font-size: 12px; } th, td { padding: 8px; } }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>医疗设备强检合规检查报告</h1>
            <div class="date">检查日期: {{ current_date }}</div>
        </div>

        <div class="summary-cards">
            <div class="card rate">
                <div class="number">{{ compliance_rate }}%</div>
                <div class="label">合规率</div>
            </div>
            <div class="card">
                <div class="number">{{ total_records }}</div>
                <div class="label">设备总数</div>
            </div>
            <div class="card">
                <div class="number danger">{{ summary.get('违规总数', 0) }}</div>
                <div class="label">违规总数</div>
            </div>
            <div class="card">
                <div class="number warning">{{ summary.get('高优先级违规数', 0) }}</div>
                <div class="label">高优先级违规</div>
            </div>
        </div>

        {% if violations %}
        <div class="charts-grid">
            <div class="chart-card">
                <h3>违规类型分布</h3>
                <div class="chart" id="pie-chart"></div>
            </div>
            <div class="chart-card">
                <h3>按设备类别统计</h3>
                <div class="chart" id="category-chart"></div>
            </div>
        </div>

        <div class="section">
            <div class="section-header">
                <h2>违规详情清单</h2>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>序号</th>
                        <th>设备编号</th>
                        <th>设备名称</th>
                        <th>设备类别</th>
                        <th>违规类型</th>
                        <th>违规描述</th>
                        <th>优先级</th>
                    </tr>
                </thead>
                <tbody>
                    {% for v in violations %}
                    <tr>
                        <td>{{ loop.index }}</td>
                        <td>{{ v.record.device_no }}</td>
                        <td>{{ v.record.device_name }}</td>
                        <td>{{ v.record.device_category }}</td>
                        <td>{{ v.violation_type.value }}</td>
                        <td>{{ v.description }}</td>
                        <td>
                            <span class="badge badge-{{ 'high' if v.priority == 1 else 'medium' if v.priority == 2 else 'low' }}">
                                {{ get_priority_label(v.priority) }}优先级
                            </span>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        {% for category, items in grouped_by_category.items() %}
        <div class="section">
            <div class="section-header">
                <h2>{{ category }} - {{ items|length }} 项违规</h2>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>设备编号</th>
                        <th>设备名称</th>
                        <th>型号</th>
                        <th>违规类型</th>
                        <th>违规描述</th>
                        <th>优先级</th>
                    </tr>
                </thead>
                <tbody>
                    {% for v in items %}
                    <tr>
                        <td>{{ v.record.device_no }}</td>
                        <td>{{ v.record.device_name }}</td>
                        <td>{{ v.record.model or '-' }}</td>
                        <td>{{ v.violation_type.value }}</td>
                        <td>{{ v.description }}</td>
                        <td>
                            <span class="badge badge-{{ 'high' if v.priority == 1 else 'medium' if v.priority == 2 else 'low' }}">
                                {{ get_priority_label(v.priority) }}优先级
                            </span>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% endfor %}

        {% else %}
        <div class="section">
            <div class="empty-state">
                <div class="icon">&#10004;</div>
                <h3>恭喜！未发现违规项</h3>
                <p>所有设备均符合强检要求</p>
            </div>
        </div>
        {% endif %}

        <div class="footer">
            <p>医疗设备强检合规自检与漏项预警系统 | 生成时间: {{ current_date }}</p>
        </div>
    </div>

    <script>
        {% if violations %}
        // 违规类型饼图
        var pieChart = echarts.init(document.getElementById('pie-chart'));
        pieChart.setOption({
            tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
            legend: { bottom: 10, left: 'center' },
            series: [{
                type: 'pie',
                radius: ['40%', '70%'],
                avoidLabelOverlap: false,
                itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 2 },
                label: { show: true, formatter: '{b}: {c}' },
                data: {{ pie_data | tojson }}
            }]
        });

        // 设备类别柱状图
        var categoryChart = echarts.init(document.getElementById('category-chart'));
        categoryChart.setOption({
            tooltip: { trigger: 'axis' },
            grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
            xAxis: { type: 'category', data: {{ category_data | map(attribute='name') | list | tojson }}, axisLabel: { rotate: 30 } },
            yAxis: { type: 'value', name: '违规数量' },
            series: [{ type: 'bar', data: {{ category_data | map(attribute='value') | list | tojson }}, itemStyle: { color: '#1890ff' }, barWidth: '50%' }]
        });
        {% endif %}

        // 响应式调整
        window.addEventListener('resize', function() {
            if (typeof pieChart !== 'undefined') pieChart.resize();
            if (typeof categoryChart !== 'undefined') categoryChart.resize();
        });
    </script>
</body>
</html>"""


def generate_html_report_with_template(
    result: ComplianceCheckResult,
    output_path: str,
    template_path: str,
    current_date: date = None,
) -> str:
    """
    使用指定模板生成 HTML 报告

    Args:
        result: 合规检查结果
        output_path: 输出文件路径
        template_path: 模板文件路径
        current_date: 检查日期

    Returns:
        输出文件的绝对路径
    """
    return generate_html_report(
        result=result,
        output_path=output_path,
        current_date=current_date,
        template_path=template_path,
    )
