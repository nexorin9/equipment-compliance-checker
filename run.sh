#!/bin/bash

echo "======================================"
echo "医疗设备强检合规检查系统"
echo "======================================"
echo ""

# 安装依赖
echo "[1/3] 安装依赖..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "依赖安装失败！"
    exit 1
fi
echo ""

# 创建输出目录
echo "[2/3] 创建输出目录..."
mkdir -p output
echo ""

# 运行检查
echo "[3/3] 运行强检合规检查..."
python -m src.cli check -i data/national_inspection_dir_sample.json -c data/calibration_records_sample.csv -o output
if [ $? -ne 0 ]; then
    echo "检查执行失败！"
    exit 1
fi
echo ""

echo "======================================"
echo "执行完成！报告已生成到 output/ 目录"
echo "======================================"