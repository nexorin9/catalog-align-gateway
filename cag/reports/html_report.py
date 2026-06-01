"""HTML可视化报告生成器"""
from typing import Dict, Any, List
from pathlib import Path
from datetime import datetime

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>医保目录版本对齐报告</title>
<style>
body { font-family: "Microsoft YaHei", "SimHei", Arial, sans-serif; margin: 20px; }
h1 { color: #2c5e8a; border-bottom: 2px solid #2c5e8a; padding-bottom: 8px; }
.summary { background: #f0f7ff; padding: 12px; border-radius: 6px; margin: 16px 0; }
.summary-item { display: inline-block; margin-right: 24px; font-size: 14px; }
.drift-table { width: 100%; border-collapse: collapse; margin: 16px 0; }
.drift-table th { background: #2c5e8a; color: white; padding: 8px; text-align: left; }
.drift-table td { padding: 8px; border-bottom: 1px solid #ddd; }
.drift-table tr:hover { background: #f9f9f9; }
.alert-box { background: #fff3cd; border: 1px solid #ffc107; padding: 10px; border-radius: 4px; margin: 8px 0; }
.footer { margin-top: 30px; color: #888; font-size: 12px; }
.severity-high { color: #c0392b; font-weight: bold; }
.severity-mid { color: #e67e22; }
</style>
</head>
<body>
<h1>医保目录版本对齐报告</h1>
<div class="summary">
  <div class="summary-item"><strong>检查时间：</strong>{check_time}</div>
  <div class="summary-item"><strong>对齐率：</strong>{aligned_rate}</div>
  <div class="summary-item"><strong>漂移率：</strong>{drift_rate}</div>
  <div class="summary-item"><strong>状态：</strong><span class="severity-{state_severity}">{state}</span></div>
</div>

<h2>对齐状态摘要</h2>
<table class="drift-table">
<tr><th>品规编码</th><th>期望版本</th><th>实际版本</th><th>漂移类型</th><th>严重程度</th><th>建议操作</th></tr>
{summary_rows}
</table>

<h2>预警详情</h2>
{alert_section}

<div class="footer">
  <p>本报告由 Catalog Alignment Gateway 自动生成 | 生成时间：{generated_at}</p>
  <p>如有问题请联系信息科</p>
</div>
</body>
</html>"""


def generate_html_report(
    check_result: Dict[str, Any],
    drift_records: List[Dict[str, Any]],
    alert_records: List[Dict[str, Any]],
) -> str:
    """
    接收检查结果 + 预警记录 + 审计链，渲染HTML
    """
    check_time = check_result.get("last_check_time", "N/A")
    aligned_rate = check_result.get("aligned_count", 0)
    drifted_count = check_result.get("drifted_count", 0)
    unknown_count = check_result.get("unknown_count", 0)
    drift_rate = check_result.get("drift_rate", 0.0)
    total = aligned_rate + drifted_count + unknown_count
    rate_display = f"{(1 - drift_rate) * 100:.1f}%" if total > 0 else "N/A"

    state = check_result.get("state", "unknown")
    state_severity = "high" if state == "drifted" else "mid" if state == "syncing" else "low"

    # Build summary rows
    summary_rows = ""
    for r in drift_records:
        severity_class = "severity-high" if r.get("severity_score", 0) >= 4 else "severity-mid"
        summary_rows += f"<tr><td>{r.get('drug_code','')}</td>"
        summary_rows += f"<td>{r.get('expected_version','')}</td>"
        summary_rows += f"<td>{r.get('actual_version','')}</td>"
        summary_rows += f"<td>{r.get('drift_type','')}</td>"
        summary_rows += f"<td class='{severity_class}'>{r.get('severity_score','')}</td>"
        summary_rows += f"<td>{r.get('action_suggestion','')}</td></tr>\n"

    if not summary_rows:
        summary_rows = "<tr><td colspan='6' style='text-align:center;color:gray'>无漂移记录</td></tr>"

    # Build alert section
    alert_section = ""
    if alert_records:
        for a in alert_records:
            alert_section += f"<div class='alert-box'>"
            alert_section += f"<strong>[预警 {a.get('alert_id','')[:8]}]</strong> "
            alert_section += f"品规 {a.get('item_id','')} - 类型: {a.get('drift_type','')} "
            alert_section += f"- 严重程度: {a.get('severity','')} "
            alert_section += f"<br>建议: {a.get('action_suggestion','')}</div>\n"
    else:
        alert_section = "<p>无预警记录</p>"

    return HTML_TEMPLATE.format(
        check_time=check_time,
        aligned_rate=rate_display,
        drift_rate=f"{drift_rate * 100:.1f}%",
        state=state,
        state_severity=state_severity,
        summary_rows=summary_rows,
        alert_section=alert_section,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )


def generate_executive_summary(
    check_result: Dict[str, Any],
    drift_records: List[Dict[str, Any]],
) -> str:
    """
    输出面向管理层的一句话说结论（对齐率/主要漂移/建议行动）
    """
    total = check_result.get("aligned_count", 0) + check_result.get("drifted_count", 0) + check_result.get("unknown_count", 0)
    drift_rate = check_result.get("drift_rate", 0.0)
    if total == 0:
        return "当前无可用对账数据，请先运行对齐检查。"
    rate_pct = (1 - drift_rate) * 100
    if rate_pct >= 95:
        verdict = "对齐情况良好"
    elif rate_pct >= 80:
        verdict = "存在部分漂移，建议关注"
    else:
        verdict = "漂移情况严重，请立即处理"
    return f"{verdict}。当前对齐率 {rate_pct:.1f}%，共 {check_result.get('drifted_count', 0)} 个品规存在版本漂移。"