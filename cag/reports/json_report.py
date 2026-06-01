"""JSON结构化报告生成器"""
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel


class AlignReport(BaseModel):
    """对齐报告 Pydantic 模型"""
    report_id: str
    generated_at: str
    check_id: Optional[str]
    aligned_count: int
    drifted_count: int
    unknown_count: int
    drift_rate: float
    items: List[Dict[str, Any]]
    alerts: List[Dict[str, Any]]


def generate_json_report(
    check_result: Dict[str, Any],
    drift_records: List[Dict[str, Any]],
    alert_records: List[Dict[str, Any]],
) -> AlignReport:
    """
    返回符合 AlignReport Pydantic模型的结构化JSON
    """
    return AlignReport(
        report_id=str(uuid.uuid4()),
        generated_at=datetime.now().isoformat(),
        check_id=check_result.get("check_id"),
        aligned_count=check_result.get("aligned_count", 0),
        drifted_count=check_result.get("drifted_count", 0),
        unknown_count=check_result.get("unknown_count", 0),
        drift_rate=check_result.get("drift_rate", 0.0),
        items=drift_records,
        alerts=alert_records,
    )


def to_oa_payload(report: AlignReport) -> Dict[str, Any]:
    """
    将 AlignReport 转换为OA系统期望的 payload 格式
    """
    return {
        "report_id": report.report_id,
        "generated_at": report.generated_at,
        "summary": {
            "aligned": report.aligned_count,
            "drifted": report.drifted_count,
            "unknown": report.unknown_count,
            "drift_rate": f"{report.drift_rate * 100:.2f}%",
        },
        "items": report.items,
        "alerts": report.alerts,
    }