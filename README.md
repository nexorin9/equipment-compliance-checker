# 医疗设备强检合规自检与漏项预警系统

将医疗设备强检目录与实际校准记录自动比对，检测漏检/过期设备，按设备类别输出待补检清单，辅助设备科在检查前主动整改。

## 核心功能

- **强检目录数据模型**：支持强检目录 JSON 加载，包含设备类别、检定周期、免检条件
- **多格式校准记录加载**：支持 CSV/JSON/Excel 格式导入实际校准记录
- **合规检查引擎**：检测漏检/超期未检/不合格在用/免检条件不符等违规项
- **HTML 清单报告**：生成带样式的 HTML 报告，包含违规汇总和按设备类别分类的详情
- **CSV 导出**：导出违规明细供 Excel 进一步分析
- **CLI 交互工具**：支持命令行批处理和交互式输入

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 准备数据

1. 准备强检目录 JSON 文件（参考 `data/national_inspection_dir_sample.json`）
2. 准备校准记录文件（CSV/JSON/Excel 格式，参考 `data/calibration_records_sample.csv`）

### 运行检查

```bash
# 命令行模式
python -m src.main check --inspection-dir data/national_inspection_dir_sample.json --calibration-file data/calibration_records_sample.csv --output-dir output

# 交互式模式
python -m src.main
```

### 输出报告

- HTML 报告：`output/compliance_report_YYYYMMDD.html`
- CSV 明细：`output/violations_YYYYMMDD.csv`

## 项目结构

```
equipment-compliance-checker/
├── .gitignore
├── README.md
├── requirements.txt
├── buymeacoffee.png
├── data/
│   ├── national_inspection_dir_sample.json
│   └── calibration_records_sample.csv
├── templates/
│   └── report_template.html
└── src/
    ├── __init__.py
    ├── config.py
    ├── models.py
    ├── cli.py
    ├── main.py
    ├── loaders/
    │   ├── __init__.py
    │   ├── directory_loader.py
    │   └── calibration_loader.py
    ├── engine/
    │   ├── __init__.py
    │   ├── rules.py
    │   └── compliance_engine.py
    └── reports/
        ├── __init__.py
        ├── html_generator.py
        └── csv_exporter.py
```

## 检测规则

| 规则 | 说明 | 优先级 |
|------|------|--------|
| 漏检/超期未检 | 上次校准日期 + 检定周期 < 当前日期 | 高 |
| 不合格在用 | 检定结论为"不合格"或"报废"但设备仍在使用 | 高 |
| 免检条件不符 | 免检到期日已过但设备仍标记为免检 | 中 |
| 设备未在目录中 | 设备类别在强检目录中找不到对应条目 | 低 |

## 适用场景

- 设备科年度强检自查
- 等级评审前设备合规准备
- 日常设备管理漏项排查

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
