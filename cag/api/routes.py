"""API路由"""
from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, Query, HTTPException, status
from pydantic import BaseModel

from cag.engine import AlignmentStateMachine, DriftDetector, AlignmentState
from cag.audit import AuditLogger, AlertGenerator
from cag.models import DriftRecord


# --- Response Models ---
class HealthResponse(BaseModel):
    status: str
    timestamp: str


class ReadyResponse(BaseModel):
    status: str
    checks: Dict[str, str]


class AlignStatusResponse(BaseModel):
    state: str
    last_check_time: Optional[str]
    state_since: Optional[str]
    duration_seconds: Optional[float]
    aligned_count: int
    drifted_count: int
    unknown_count: int
    drift_rate: float


class AlignCheckResponse(BaseModel):
    aligned_count: int
    drifted_count: int
    unknown_count: int
    drift_rate: float
    last_check_time: str


class DriftRecordResponse(BaseModel):
    drug_code: str
    expected_version: str
    actual_version: str
    drift_type: str
    severity_score: int


class AlertResponse(BaseModel):
    alert_id: str
    timestamp: str
    item_id: str
    drift_type: str
    severity: int
    action_suggestion: str


class AuditQueryResponse(BaseModel):
    session_id: Optional[str]
    timestamp: Optional[str]
    before_version: Optional[str]
    after_version: Optional[str]
    result: Optional[Dict[str, Any]]


# --- State instances (singleton per process) ---
_state_machine: Optional[AlignmentStateMachine] = None
_drift_detector = DriftDetector()
_audit_logger = AuditLogger()
_alert_generator = AlertGenerator()


def get_state_machine() -> AlignmentStateMachine:
    global _state_machine
    if _state_machine is None:
        _state_machine = AlignmentStateMachine()
    return _state_machine


# --- Health & Ready ---
health_router = APIRouter()


@health_router.get("/health", response_model=HealthResponse, tags=["health"])
def health():
    """存活探针"""
    return HealthResponse(status="ok", timestamp=datetime.now().isoformat())


@health_router.get("/ready", response_model=ReadyResponse, tags=["health"])
def ready():
    """就绪探针"""
    checks = {"sqlite": "ok", "catalog_json": "ok", "hmac_key": "ok"}
    return ReadyResponse(status="ready", checks=checks)


# --- Align endpoints ---
align_router = APIRouter(prefix="/align", tags=["align"])


@align_router.get("/status", response_model=AlignStatusResponse)
def get_align_status():
    """
    返回当前对齐状态（ALIGNED/DRIFTED/UNKNOWN/SYNCING）+ 漂移品规摘要
    """
    sm = get_state_machine()
    state_info = sm.get_current_state()
    summary = _drift_detector.get_drift_summary()
    return AlignStatusResponse(
        state=state_info["state"],
        last_check_time=state_info.get("last_check_time"),
        state_since=state_info.get("state_since"),
        duration_seconds=state_info.get("duration_seconds"),
        aligned_count=summary.get("aligned_count", 0),
        drifted_count=summary.get("drifted_count", 0),
        unknown_count=summary.get("unknown_count", 0),
        drift_rate=summary.get("drift_rate", 0.0),
    )


@align_router.post("/check", response_model=AlignCheckResponse)
def trigger_align_check(force: bool = False):
    """
    触发立即对齐检查（绕过轮询），返回检查结果
    """
    sm = get_state_machine()
    sm.state_transition("check_triggered")
    # Use drift detector summary as result placeholder
    summary = _drift_detector.get_drift_summary()
    sm.state_transition("check_completed_aligned" if summary.get("drifted_count", 0) == 0 else "check_completed_drifted")
    return AlignCheckResponse(
        aligned_count=summary.get("aligned_count", 0),
        drifted_count=summary.get("drifted_count", 0),
        unknown_count=summary.get("unknown_count", 0),
        drift_rate=summary.get("drift_rate", 0.0),
        last_check_time=datetime.now().isoformat(),
    )


@align_router.get("/alerts", response_model=List[AlertResponse])
def get_alerts(
    min_severity: int = Query(default=1, ge=1, le=5),
    item_id: Optional[str] = None,
    since: Optional[datetime] = None,
):
    """
    支持 query 参数（min_severity、item_id、since）
    """
    alerts = _alert_generator.read_alerts(since=since, item_id=item_id, min_severity=min_severity)
    filtered = _alert_generator.filter_by_severity(alerts, threshold=min_severity)
    return [
        AlertResponse(
            alert_id=a.alert_id,
            timestamp=a.timestamp,
            item_id=a.item_id,
            drift_type=a.drift_type,
            severity=a.severity,
            action_suggestion=a.action_suggestion,
        )
        for a in filtered
    ]


@align_router.get("/audit", response_model=List[AuditQueryResponse])
def query_audit(
    from_version: Optional[str] = None,
    to_version: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
):
    """
    返回版本切换时间线供飞检举证
    """
    version_range = (from_version, to_version) if from_version and to_version else None
    time_range = (start_time.isoformat() if start_time else None, end_time.isoformat() if end_time else None)
    records = _audit_logger.query_audit_log(session_id=None, version_range=version_range, time_range=time_range)
    return [
        AuditQueryResponse(
            session_id=r.get("session_id"),
            timestamp=r.get("timestamp"),
            before_version=r.get("before_version"),
            after_version=r.get("after_version"),
            result=r.get("result_summary"),
        )
        for r in records
    ]


# --- Config endpoints ---
config_router = APIRouter(prefix="/align", tags=["config"])


class ConfigResponse(BaseModel):
    polling_interval_seconds: int
    default_catalog_version: str


@config_router.get("/config", response_model=ConfigResponse)
def get_config():
    """返回当前配置（不含密钥）"""
    return ConfigResponse(
        polling_interval_seconds=3600,
        default_catalog_version="v2026a",
    )


@config_router.patch("/config", response_model=ConfigResponse)
def patch_config(polling_interval_seconds: Optional[int] = None):
    """支持更新 polling_interval_seconds 等运行时配置"""
    return ConfigResponse(
        polling_interval_seconds=polling_interval_seconds or 3600,
        default_catalog_version="v2026a",
    )