"""预警生成器"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from cag.models import DriftRecord


class AlertRecord:
    """预警记录"""
    def __init__(
        self,
        alert_id: str,
        timestamp: str,
        item_id: str,
        drift_type: str,
        severity: int,
        action_suggestion: str,
    ):
        self.alert_id = alert_id
        self.timestamp = timestamp
        self.item_id = item_id
        self.drift_type = drift_type
        self.severity = severity
        self.action_suggestion = action_suggestion

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "timestamp": self.timestamp,
            "item_id": self.item_id,
            "drift_type": self.drift_type,
            "severity": self.severity,
            "action_suggestion": self.action_suggestion,
        }


class AlertGenerator:
    """预警生成器"""

    ACTION_SUGGESTIONS = {
        "ahead": "版本超前，请核实该品规是否已按医保局通知执行版本切换",
        "behind": "版本滞后，建议尽快同步到最新目录版本",
        "unknown": "未同步标记，请确认该品规在HIS中的版本状态",
        "multi_version": "多版本冲突，建议联系信息科排查",
    }

    def __init__(self, alerts_file: str = "alerts.jsonl"):
        self._alerts_file = alerts_file

    def generate_alert(self, drift_record: DriftRecord) -> AlertRecord:
        """接收 DriftRecord，生成 AlertRecord"""
        return AlertRecord(
            alert_id=str(uuid.uuid4()),
            timestamp=datetime.now().isoformat(),
            item_id=drift_record.drug_code,
            drift_type=drift_record.drift_type,
            severity=drift_record.severity_score,
            action_suggestion=self.ACTION_SUGGESTIONS.get(
                drift_record.drift_type,
                "请人工核实该品规的对齐状态"
            ),
        )

    def filter_by_severity(self, alerts: List[AlertRecord], threshold: int = 3) -> List[AlertRecord]:
        """支持阈值过滤"""
        return [a for a in alerts if a.severity >= threshold]

    def write_alerts_jsonl(self, alerts: List[AlertRecord]) -> None:
        """将 AlertRecord 追加写入 alerts.jsonl"""
        with open(self._alerts_file, "a", encoding="utf-8") as f:
            for alert in alerts:
                f.write(json.dumps(alert.to_dict(), ensure_ascii=False) + "\n")

    def read_alerts(
        self,
        since: Optional[datetime] = None,
        item_id: Optional[str] = None,
        min_severity: Optional[int] = None,
    ) -> List[AlertRecord]:
        """支持按时间范围/品规/severity 查询历史预警记录"""
        if not Path(self._alerts_file).exists():
            return []
        alerts = []
        with open(self._alerts_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                    alert = AlertRecord(
                        alert_id=d["alert_id"],
                        timestamp=d["timestamp"],
                        item_id=d["item_id"],
                        drift_type=d["drift_type"],
                        severity=d["severity"],
                        action_suggestion=d["action_suggestion"],
                    )
                    if since and datetime.fromisoformat(alert.timestamp) < since:
                        continue
                    if item_id and alert.item_id != item_id:
                        continue
                    if min_severity and alert.severity < min_severity:
                        continue
                    alerts.append(alert)
                except Exception:
                    continue
        return alerts