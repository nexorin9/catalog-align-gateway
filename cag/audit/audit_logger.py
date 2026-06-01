"""审计日志归档"""
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any


class AuditLogger:
    """结构化审计日志归档"""

    def __init__(self, audit_file: str = "audit_log.jsonl"):
        self._audit_file = audit_file

    def log_align_check(
        self,
        session_id: str,
        before_version: Optional[str],
        after_version: Optional[str],
        result_summary: Dict[str, Any],
    ) -> None:
        """记录一次对齐检查"""
        entry = {
            "event_type": "align_check",
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "before_version": before_version,
            "after_version": after_version,
            "result_summary": result_summary,
        }
        self._append(entry)

    def log_version_change(
        self,
        version_id: str,
        effective_date: str,
        affected_items: List[str],
    ) -> None:
        """记录版本切换事件"""
        entry = {
            "event_type": "version_change",
            "version_id": version_id,
            "timestamp": datetime.now().isoformat(),
            "effective_date": effective_date,
            "affected_items": affected_items,
        }
        self._append(entry)

    def query_audit_log(
        self,
        session_id: Optional[str] = None,
        version_range: Optional[tuple] = None,
        time_range: Optional[tuple] = None,
    ) -> List[Dict[str, Any]]:
        """支持按 session_id、version_range、time_range 查询"""
        if not Path(self._audit_file).exists():
            return []
        results = []
        with open(self._audit_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    if session_id and entry.get("session_id") != session_id:
                        continue
                    if version_range:
                        from_ver, to_ver = version_range
                        if entry.get("version_id") not in (from_ver, to_ver):
                            continue
                    if time_range:
                        start_time, end_time = time_range
                        ts = entry.get("timestamp", "")
                        if ts < start_time or ts > end_time:
                            continue
                    results.append(entry)
                except Exception:
                    continue
        return results

    def export_audit_html(self, records: List[Dict[str, Any]]) -> str:
        """将查询结果导出为 HTML 表格"""
        rows = ""
        for r in records:
            rows += f"<tr><td>{r.get('event_type','')}</td><td>{r.get('timestamp','')}</td>"
            rows += f"<td>{r.get('version_id','')}</td><td>{r.get('session_id','')}</td></tr>\n"
        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>审计日志</title></head>
<body><h1>审计日志查询结果</h1>
<table border="1" cellpadding="4">
<tr><th>事件类型</th><th>时间戳</th><th>版本ID</th><th>会话ID</th></tr>
{rows}
</table></body></html>"""
        return html

    def _append(self, entry: Dict[str, Any]) -> None:
        with open(self._audit_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")