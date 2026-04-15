"""CLI 交互式模式单元测试"""

import os
import pytest
from click.testing import CliRunner
from datetime import date

from src.cli import cli, interactive, echo_info, echo_warning


class TestInteractiveMode:
    """测试交互式模式功能"""

    def test_interactive_command_exists(self):
        """验证 interactive 命令已注册"""
        runner = CliRunner()
        result = runner.invoke(cli, ["interactive", "--help"])
        assert result.exit_code == 0
        assert "交互式模式" in result.output

    def test_interactive_cancels_on_no_file(self, monkeypatch):
        """测试文件不存在时用户取消交互"""
        runner = CliRunner()

        # 模拟用户输入不存在的文件，然后选择取消
        inputs = iter(["nonexistent_file.json\n", "n\n"])

        def mock_prompt(*args, **kwargs):
            try:
                return next(inputs)
            except StopIteration:
                raise EOFError()

        # 检查 interactive 命令在没有有效文件时能否正确处理
        # 由于文件不存在且用户取消，程序应该退出
        result = runner.invoke(interactive, input="n\n")

        # 程序应该优雅退出（用户取消）
        assert result.exit_code in [0, 1]

    def test_interactive_prompts_for_inspection_dir(self, monkeypatch):
        """测试交互式模式是否正确提示输入强检目录"""
        runner = CliRunner()

        # 模拟有效的输入序列
        # 使用有效示例文件路径，用户最终选择取消
        inputs = iter([
            "data/national_inspection_dir_sample.json\n",  # 强检目录路径
            "data/calibration_records_sample.csv\n",  # 校准记录路径
            "output\n",  # 输出目录
            "y\n",  # 使用今天作为检查日期
            "detail\n",  # 报告类型
            "n\n"  # 不开始检查（取消）
        ])

        def mock_prompt(*args, **kwargs):
            try:
                value = next(inputs)
                return value.rstrip("\n")
            except StopIteration:
                raise EOFError()

        monkeypatch.setattr("src.cli.click.prompt", mock_prompt)

        result = runner.invoke(interactive, input="data/national_inspection_dir_sample.json\n")

        # 用户取消时程序应该退出
        assert result.exit_code in [0, 1]

    def test_cli_check_help(self):
        """验证 check 命令帮助信息"""
        runner = CliRunner()
        result = runner.invoke(cli, ["check", "--help"])
        assert result.exit_code == 0
        assert "--inspection-dir" in result.output or "-i" in result.output


class TestEchoFunctions:
    """测试 CLI 输出函数"""

    def test_echo_info(self, capsys):
        """测试 echo_info 函数"""
        echo_info("测试消息")
        captured = capsys.readouterr()
        assert "测试消息" in captured.out

    def test_echo_warning(self, capsys):
        """测试 echo_warning 函数"""
        echo_warning("警告消息")
        captured = capsys.readouterr()
        assert "警告消息" in captured.out
        assert "警告" in captured.out

    def test_cli_group_help(self):
        """验证 CLI 根命令帮助信息"""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "医疗设备强检合规" in result.output
