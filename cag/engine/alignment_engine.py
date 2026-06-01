"""对齐监控引擎"""
import json
import uuid
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any, List

from cag.models import DriftRecord


class AlignmentState(str, Enum):
    """对齐状态枚举"""
    ALIGNED = "aligned"
    DRIFTED = "drifted"
    UNKNOWN = "unknown"
    SYNCING = "syncing"


class AlignmentStateMachine:
    """对齐状态机：四态转换"""

    def __init__(self, state_file: Optional[str] = None):
        self._state_file = state_file
        self._state: AlignmentState = AlignmentState.UNKNOWN
        self._last_check_time: Optional[datetime] = None
        self._state_since: Optional[datetime] = None
        self._load()

    def state_transition(self, event: str) -> AlignmentState:
        """接收事件并执行状态转换"""
        now = datetime.now()
        prev_state = self._state

        if event == "check_triggered":
            # Check triggered event - state stays same but records check time
            pass
        elif event == "mapping_updated":
            # Mapping updated - transition based on current mapping
            pass
        elif event == "version_changed":
            # Version changed - move to syncing
            self._state = AlignmentState.SYNCING
            self._state_since = now
        elif event == "check_completed_aligned":
            self._state = AlignmentState.ALIGNED
            self._state_since = now
        elif event == "check_completed_drifted":
            self._state = AlignmentState.DRIFTED
            self._state_since = now
        elif event == "check_completed_unknown":
            self._state = AlignmentState.UNKNOWN
            self._state_since = now
        elif event == "sync_started":
            self._state = AlignmentState.SYNCING
            self._state_since = now
        elif event == "sync_completed":
            self._state = AlignmentState.ALIGNED
            self._state_since = now

        self._last_check_time = now
        if prev_state != self._state:
            self._save()
        return self._state

    def get_current_state(self) -> Dict[str, Any]:
        """返回当前状态 + 最后检查时间 + 状态持续时长"""
        now = datetime.now()
        duration_seconds = None
        if self._state_since:
            duration_seconds = (now - self._state_since).total_seconds()
        return {
            "state": self._state.value,
            "last_check_time": self._last_check_time.isoformat() if self._last_check_time else None,
            "state_since": self._state_since.isoformat() if self._state_since else None,
            "duration_seconds": duration_seconds,
        }

    def emit_state_change_event(self, event_type: str, details: Dict[str, Any]) -> None:
        """状态转换时写入审计日志"""
        audit_entry = {
            "event_id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "state_before": self._state.value,
            "details": details,
        }
        self._append_audit_log(audit_entry)

    def _load(self) -> None:
        if self._state_file and Path(self._state_file).exists():
            try:
                data = json.loads(Path(self._state_file).read_text(encoding="utf-8"))
                self._state = AlignmentState(data.get("state", "unknown"))
                self._last_check_time = datetime.fromisoformat(data["last_check_time"]) if data.get("last_check_time") else None
                self._state_since = datetime.fromisoformat(data["state_since"]) if data.get("state_since") else None
            except Exception:
                pass

    def _save(self) -> None:
        if self._state_file:
            data = {
                "state": self._state.value,
                "last_check_time": self._last_check_time.isoformat() if self._last_check_time else None,
                "state_since": self._state_since.isoformat() if self._state_since else None,
            }
            Path(self._state_file).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def _append_audit_log(self, entry: Dict[str, Any]) -> None:
        if self._state_file:
            audit_file = Path(self._state_file).with_suffix(".audit.jsonl")
            with open(audit_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")


class DriftType(str, Enum):
    """漂移类型枚举"""
    AHEAD = "ahead"      # 超前
    BEHIND = "behind"    # 滞后
    UNKNOWN = "unknown"  # 未知
    MULTI_VERSION = "multi_version"  # 多版本冲突


class DriftDetector:
    """漂移检测规则"""

    def __init__(self):
        self._records: List[DriftRecord] = []

    def detect(self, expected_versions: Dict[str, str], actual_versions: Dict[str, str]) -> List[DriftRecord]:
        """
        接收期望版本列表 vs 实际版本列表，输出 DriftRecord[]
        """
        records = []
        for drug_code, expected in expected_versions.items():
            actual = actual_versions.get(drug_code, "null")
            if actual == "null":
                drift_type = DriftType.UNKNOWN
            elif expected != actual:
                # Simple version comparison
                diff = self._compare_versions(actual, expected)
                if diff[0] > 0 or (diff[0] == 0 and sum(diff) > 0):
                    drift_type = DriftType.AHEAD
                else:
                    drift_type = DriftType.BEHIND
            else:
                continue  # aligned

            severity = self.compute_drift_severity(drift_type, drug_code)
            records.append(DriftRecord(
                drug_code=drug_code,
                expected_version=expected,
                actual_version=actual,
                drift_type=drift_type,
                severity_score=severity,
            ))
        self._records = records
        return records

    def classify_drift(self, expected: str, actual: str) -> DriftType:
        """根据版本号比较结果分类 drift_type"""
        if actual == "null":
            return DriftType.UNKNOWN
        if expected == actual:
            return DriftType.UNKNOWN  # aligned
        if self._compare_versions(actual, expected) > 0:
            return DriftType.AHEAD
        return DriftType.BEHIND

    def compute_drift_severity(self, drift_type: DriftType, drug_code: str) -> int:
        """根据漂移类型和影响范围计算 severity_score（1–5）"""
        if drift_type == DriftType.AHEAD:
            return 5  # 超前更严重
        elif drift_type == DriftType.BEHIND:
            return 3
        elif drift_type == DriftType.MULTI_VERSION:
            return 4
        return 1

    def get_drift_summary(self) -> Dict[str, Any]:
        """返回漂移汇总"""
        if not self._records:
            return {"drifted_count": 0, "unknown_count": 0, "aligned_count": 0, "drift_rate": 0.0}
        drifted = sum(1 for r in self._records if r.drift_type != DriftType.UNKNOWN)
        unknown = sum(1 for r in self._records if r.drift_type == DriftType.UNKNOWN)
        total = len(self._records)
        return {
            "drifted_count": drifted,
            "unknown_count": unknown,
            "aligned_count": total - drifted - unknown,
            "drift_rate": drifted / total if total > 0 else 0.0,
        }

    @staticmethod
    def _compare_versions(v1: str, v2: str) -> tuple:
        """Compare version strings. Returns tuple difference."""
        def parse_version(v: str) -> tuple:
            v = v.lstrip("v")
            parts = v.replace("-", ".").split(".")
            return tuple(int(p) if p.isdigit() else 0 for p in parts)
        pvp1, pvp2 = parse_version(v1), parse_version(v2)
        # Pad to same length
        max_len = max(len(pvp1), len(pvp2))
        pvp1 += (0,) * (max_len - len(pvp1))
        pvp2 += (0,) * (max_len - len(pvp2))
        return tuple(a - b for a, b in zip(pvp1, pvp2))

    @property
    def records(self) -> List[DriftRecord]:
        return self._records


class PollingScheduler:
    """定期轮询调度器"""

    def __init__(self, interval_seconds: int = 3600):
        self._interval_seconds = interval_seconds
        self._last_check: Optional[datetime] = None
        self._urgent_pending: bool = False

    def trigger_poll(self) -> bool:
        """Trigger polling if interval has passed"""
        now = datetime.now()
        if self._last_check is None:
            self._last_check = now
            return True
        elapsed = (now - self._last_check).total_seconds()
        if elapsed >= self._interval_seconds or self._urgent_pending:
            self._last_check = now
            self._urgent_pending = False
            return True
        return False

    def urgent_check(self) -> None:
        """绕过轮询间隔，立即触发紧急检查"""
        self._urgent_pending = True

    def get_last_check_timestamp(self) -> Optional[datetime]:
        """返回最近检查时间"""
        return self._last_check

    def set_polling_interval(self, interval_seconds: int) -> None:
        """设置轮询间隔"""
        self._interval_seconds = interval_seconds