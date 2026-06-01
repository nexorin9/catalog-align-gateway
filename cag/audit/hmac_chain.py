"""HMAC审计链"""
import hashlib
import hmac
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple


class HmacAuditChain:
    """基于HMAC-SHA256的防篡改审计链"""

    def __init__(self, hmac_key: str, chain_file: str = "audit_chain.jsonl"):
        self._hmac_key = hmac_key.encode("utf-8")
        self._chain_file = chain_file
        self._sequence_id: int = 0
        self._prev_hash: str = "0" * 64  # Genesis hash
        self._load_head()

    def _load_head(self) -> None:
        if Path(self._chain_file).exists():
            try:
                lines = Path(self._chain_file).read_text(encoding="utf-8").strip().split("\n")
                if lines:
                    last = json.loads(lines[-1])
                    self._sequence_id = last["sequence_id"] + 1
                    self._prev_hash = last["content_hash"]
            except Exception:
                pass

    def anchor(self, action: str, content: str) -> str:
        """计算 content 的 SHA256 哈希，用 HMAC 签名，链接到前序哈希"""
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        # Build entry without hmac_signature first
        entry_data = {
            "sequence_id": self._sequence_id,
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "content": content,
            "content_hash": content_hash,
            "prev_hash": self._prev_hash,
        }
        entry_bytes = json.dumps(entry_data, sort_keys=True, ensure_ascii=False).encode("utf-8")
        hmac_signature = hmac.new(self._hmac_key, entry_bytes, hashlib.sha256).hexdigest()
        entry_data["hmac_signature"] = hmac_signature
        # Write to file
        with open(self._chain_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry_data, ensure_ascii=False) + "\n")
        self._sequence_id += 1
        self._prev_hash = content_hash
        return hmac_signature

    def verify_chain(self) -> Tuple[bool, Optional[int]]:
        """验证整条链的完整性，返回 (is_valid, failed_step_index)"""
        if not Path(self._chain_file).exists():
            return True, None
        try:
            lines = Path(self._chain_file).read_text(encoding="utf-8").strip().split("\n")
            prev_hash = "0" * 64
            for i, line in enumerate(lines):
                entry = json.loads(line)
                # Verify hmac_signature
                entry_copy = {k: v for k, v in entry.items() if k != "hmac_signature"}
                entry_bytes = json.dumps(entry_copy, sort_keys=True, ensure_ascii=False).encode("utf-8")
                expected_sig = hmac.new(self._hmac_key, entry_bytes, hashlib.sha256).hexdigest()
                if not hmac.compare_digest(entry["hmac_signature"], expected_sig):
                    return False, i
                # Verify chain linkage
                if entry["prev_hash"] != prev_hash:
                    return False, i
                prev_hash = entry["content_hash"]
            return True, None
        except Exception as e:
            return False, 0

    def get_chain_head(self) -> str:
        """返回当前链的最新哈希"""
        return self._prev_hash

    def export_chain_jsonl(self) -> List[Dict[str, Any]]:
        """将完整链写入 audit_chain.jsonl"""
        if not Path(self._chain_file).exists():
            return []
        with open(self._chain_file, "r", encoding="utf-8") as f:
            return [json.loads(line) for line in f]