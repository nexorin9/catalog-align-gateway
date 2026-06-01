"""医保目录解析器"""
import re
from datetime import date, datetime
from typing import Optional, List, Dict, Any
from dateutil import parser as date_parser

from cag.models import (
    CatalogEntry,
    CatalogVersion,
    DrugItem,
    IndicationLimit,
    ReimbursementRate,
    EffectiveDateRange,
    CatalogEntryList,
)


class CatalogParser:
    """目录JSON解析器"""

    def __init__(self, catalog_data: Dict[str, Any]):
        self._data = catalog_data

    def parse_version_id(self) -> str:
        """从目录JSON提取顶层 version_id，支持 v2026a、v2026b 等格式规范化"""
        version_id = self._data.get("version_id", "")
        if not version_id:
            raise ValueError("目录JSON缺少 version_id 字段")
        version_id = version_id.strip()
        # 规范化格式：确保以 v 开头
        if version_id and not version_id.startswith("v"):
            version_id = "v" + version_id
        return version_id

    def parse_drug_list(self) -> List[DrugItem]:
        """返回 DrugItem 列表，处理 drug_code 重复去重（多规格合并场景）"""
        items: List[DrugItem] = []
        seen_codes: set = set()

        # 从顶层 drug_list 获取
        drug_list = self._data.get("drug_list", [])
        if not drug_list and "list" in self._data:
            drug_list = self._data.get("list", [])

        for entry in drug_list:
            drug_code = entry.get("drug_code", "")
            if not drug_code or drug_code in seen_codes:
                continue
            seen_codes.add(drug_code)

            # 报销比例
            reimb_rate = None
            if "reimbursement_rate" in entry:
                rr = entry["reimbursement_rate"]
                if isinstance(rr, (int, float)):
                    reimb_rate = ReimbursementRate(rate=float(rr))
                elif isinstance(rr, dict):
                    reimb_rate = ReimbursementRate(**rr)

            # 适应症限制
            indication_limits = None
            if "indication_limits" in entry and entry["indication_limits"]:
                indication_limits = [
                    IndicationLimit(**il) if isinstance(il, dict) else il
                    for il in entry["indication_limits"]
                ]

            item = DrugItem(
                drug_code=drug_code,
                drug_name=entry.get("drug_name", ""),
                spec=entry.get("spec"),
                unit=entry.get("unit"),
                reimbursement_rate=reimb_rate,
                indication_limits=indication_limits,
                commercial_insurance_link=entry.get("commercial_insurance_link"),
                insurance_catalog_link=entry.get("insurance_catalog_link"),
            )
            items.append(item)

        return items

    def parse_effective_dates(self) -> EffectiveDateRange:
        """提取 effective_date_range，支持「未来生效」「已生效」「已失效」三态分类"""
        edr = self._data.get("effective_date_range", {})
        if isinstance(edr, dict):
            effective_date_str = edr.get("effective_date")
            start_str = edr.get("start")
            end_str = edr.get("end")

            effective_date = None
            start = None
            end = None

            if effective_date_str:
                effective_date = self._parse_date(effective_date_str)
            if start_str:
                start = self._parse_date(start_str)
            if end_str:
                end = self._parse_date(end_str)

            return EffectiveDateRange(
                effective_date=effective_date,
                start=start,
                end=end,
            )
        return EffectiveDateRange()

    def parse_commercial_insurance_links(self) -> List[str]:
        """提取商保联动字段"""
        links: List[str] = []
        drug_list = self._data.get("drug_list", []) or self._data.get("list", [])
        for entry in drug_list:
            link = entry.get("commercial_insurance_link") or entry.get("insurance_catalog_link")
            if link and link not in links:
                links.append(link)
        return links

    def parse_indication_limits(self) -> List[IndicationLimit]:
        """提取适应症限制字段"""
        limits: List[IndicationLimit] = []
        drug_list = self._data.get("drug_list", []) or self._data.get("list", [])
        for entry in drug_list:
            if "indication_limits" in entry and entry["indication_limits"]:
                for il in entry["indication_limits"]:
                    if isinstance(il, dict):
                        limit = IndicationLimit(**il)
                        if limit not in limits:
                            limits.append(limit)
        return limits

    @staticmethod
    def _parse_date(value: Any) -> Optional[date]:
        """解析日期字符串"""
        if value is None:
            return None
        if isinstance(value, date):
            return value
        if isinstance(value, datetime):
            return value.date()
        try:
            return date_parser.parse(str(value)).date()
        except Exception:
            return None


class MultiVersionDetector:
    """检测同一药品多版本并存"""

    def __init__(self, entries: List[CatalogEntry]):
        self._entries = entries

    def detect_duplicates(self) -> Dict[str, List[CatalogEntry]]:
        """检测同一 drug_code 的重复条目"""
        duplicates: Dict[str, List[CatalogEntry]] = {}
        for entry in self._entries:
            key = entry.drug_code
            if key not in duplicates:
                duplicates[key] = []
            duplicates[key].append(entry)
        return {k: v for k, v in duplicates.items() if len(v) > 1}


class VersionConflictDetector:
    """版本冲突检测"""

    def __init__(self, entries: List[CatalogEntry]):
        self._entries = entries

    def detect_conflicts(self) -> List[Dict[str, Any]]:
        """输出冲突清单"""
        duplicates = MultiVersionDetector(self._entries).detect_duplicates()
        conflicts = []
        for drug_code, entries in duplicates.items():
            version_tags = [e.catalog_version_tag for e in entries if e.catalog_version_tag]
            if len(set(version_tags)) > 1:
                conflicts.append({
                    "drug_code": drug_code,
                    "versions": version_tags,
                    "conflict_reason": "同一药品存在多个目录版本并存"
                })
        return conflicts


class EffectiveScheduleSorter:
    """按生效日期排序所有版本"""

    def __init__(self, entries: List[CatalogEntry]):
        self._entries = entries

    def sort(self) -> List[CatalogEntry]:
        """返回按生效日期排序的时间线列表"""
        def get_effective_date(entry: CatalogEntry):
            edr = entry.effective_date_range
            if edr and edr.effective_date:
                return edr.effective_date
            if edr and edr.start:
                return edr.start
            return date.max
        return sorted(self._entries, key=get_effective_date)