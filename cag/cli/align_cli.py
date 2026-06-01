"""Typer CLI主命令框架"""
import json
import typer
from pathlib import Path
from typing import Optional

app = typer.Typer(
    name="align-cli",
    help="Catalog Alignment Gateway - 医保目录版本对齐CLI工具",
    add_completion=False,
)


@app.callback()
def callback(
    config: Optional[str] = typer.Option(None, "--config", help="指定配置文件路径"),
    verbose: bool = typer.Option(False, "--verbose", help="开启 DEBUG 日志输出"),
    version: bool = typer.Option(False, "--version", help="显示版本信息"),
):
    """全局参数"""
    if version:
        typer.echo("align-cli 1.0.0")
        raise typer.Exit()
    if verbose:
        import logging
        logging.basicConfig(level=logging.DEBUG)


@app.command("check")
def check(
    catalog: Optional[str] = typer.Option(None, "--catalog", help="指定目录JSON路径（默认从 config 读取）"),
    his_dict: Optional[str] = typer.Option(None, "--his-dict", help="指定HIS字典路径（默认从 config 读取）"),
    lis_mapping: Optional[str] = typer.Option(None, "--lis-mapping", help="指定LIS关联表路径（可选）"),
    output: Optional[str] = typer.Option(None, "--output", help="指定输出文件路径（默认 stdout）"),
):
    """
    触发立即对齐检查，输出对齐状态到控制台
    """
    typer.echo("[align-cli] check 命令已调用")
    typer.echo(f"  --catalog: {catalog}")
    typer.echo(f"  --his-dict: {his_dict}")
    typer.echo(f"  --lis-mapping: {lis_mapping}")
    typer.echo("  --output: stdout (default)")

    # Placeholder output - actual implementation would load data and run alignment
    result = {
        "aligned_count": 0,
        "drifted_count": 0,
        "unknown_count": 0,
        "drift_rate": 0.0,
        "message": "Use align-cli check with real data paths for actual results",
    }
    output_str = json.dumps(result, ensure_ascii=False, indent=2)
    if output:
        Path(output).write_text(output_str, encoding="utf-8")
        typer.echo(f"结果已写入: {output}")
    else:
        typer.echo(output_str)


@app.command("status")
def status(
    format: str = typer.Option("table", "--format", help="输出格式（table/json/yaml）"),
):
    """
    查询当前对齐状态，不触发新检查
    """
    typer.echo("[align-cli] status 命令已调用")
    typer.echo(f"  --format: {format}")

    result = {
        "state": "unknown",
        "last_check_time": None,
        "message": "Use align-cli status with real data for actual results",
    }
    if format == "json":
        typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        typer.echo(f"State: {result['state']}")
        typer.echo(f"Last check: {result['last_check_time']}")


@app.command("report")
def report(
    format: str = typer.Option("html", "--format", help="报告格式（html/json）"),
    output: Optional[str] = typer.Option(None, "--output", help="输出文件路径（必需）"),
    from_version: Optional[str] = typer.Option(None, "--from-version", help="版本范围过滤（起始版本）"),
    to_version: Optional[str] = typer.Option(None, "--to-version", help="版本范围过滤（目标版本）"),
    include_alerts: bool = typer.Option(True, "--include-alerts", help="是否包含预警详情"),
    include_audit_chain: bool = typer.Option(True, "--include-audit-chain", help="是否包含HMAC审计链"),
):
    """
    生成HTML/JSON报告文件
    """
    if output is None:
        typer.echo("错误：--output 为必需参数", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"[align-cli] report 命令已调用")
    typer.echo(f"  --format: {format}")
    typer.echo(f"  --output: {output}")

    if format == "html":
        html_content = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>目录对齐报告</title></head>
<body><h1>医保目录版本对齐报告</h1>
<p><strong>注意：</strong>这是占位报告。请使用真实数据路径运行 check 命令生成实际报告。</p>
<table border="1" cellpadding="4">
<tr><th>品规</th><th>状态</th><th>说明</th></tr>
<tr><td colspan="3" style="color:gray;text-align:center;">占位数据</td></tr>
</table>
</body></html>"""
        Path(output).write_text(html_content, encoding="utf-8")
        typer.echo(f"HTML 报告已生成: {output}")
    else:
        json_content = json.dumps({"message": "placeholder"}, ensure_ascii=False, indent=2)
        Path(output).write_text(json_content, encoding="utf-8")
        typer.echo(f"JSON 报告已生成: {output}")


if __name__ == "__main__":
    app()