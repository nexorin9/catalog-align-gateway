"""HIS字典映射引擎"""
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

from cag.models import CatalogEntry, HisDrugEntry, HisDictSnapshot
from cag.parsers import CatalogParser


class HisDictMapper:
    """HIS字典→目录版本映射关系构建"""

    def __init__(self, his_snapshot: HisDictSnapshot, catalog_entries: List[CatalogEntry]):
        self._his_snapshot = his_snapshot
        self._catalog_entries = catalog_entries
        self._catalog_version_by_code: Dict[str, str] = {
            e.drug_code: e.catalog_version_tag for e in catalog_entries
        }

    def build_mapping(self) -> Dict[str, Dict[str, str]]:
        """
        构建 drug_code→catalog_version 映射表
        返回: {drug_code: {"his_tag": str|null, "catalog_tag": str|null, "status": "aligned"|"drifted"|"unknown"}}
        """
        result: Dict[str, Dict[str, str]] = {}
        for his_entry in self._his_snapshot.entries:
            drug_code = his_entry.drug_id  # HIS 中 drug_id 即 drug_code
            catalog_tag = self._catalog_version_by_code.get(drug_code)
            his_tag = his_entry.catalog_version_tag
            if catalog_tag is None:
                status = "unknown"
            elif his_tag is None:
                status = "unknown"
            elif his_tag == catalog_tag:
                status = "aligned"
            else:
                status = "drifted"
            result[drug_code] = {
                "his_tag": his_tag or "null",
                "catalog_tag": catalog_tag or "null",
                "status": status,
            }
        return result

    def resolve_unknown_mapping(self) -> List[str]:
        """对 catalog_version_tag 为 null 的品规，标记为「未同步」"""
        return [
            entry.drug_id
            for entry in self._his_snapshot.entries
            if entry.catalog_version_tag is None
        ]

    def detect_drift(self) -> List[Dict[str, str]]:
        """对比期望版本（来自目录）vs实际版本（来自HIS字典 tag），输出漂移品规列表"""
        drifted = []
        mapping = self.build_mapping()
        for drug_code, info in mapping.items():
            if info["status"] == "drifted":
                drifted.append({
                    "drug_code": drug_code,
                    "expected": info["catalog_tag"],
                    "actual": info["his_tag"],
                })
        return drifted

    def mapping_quality_report(self) -> Dict[str, float]:
        """输出映射覆盖率、未知率、多版本冲突率"""
        mapping = self.build_mapping()
        total = len(mapping)
        if total == 0:
            return {"total": 0, "aligned_rate": 0.0, "unknown_rate": 0.0, "drifted_rate": 0.0}
        aligned = sum(1 for v in mapping.values() if v["status"] == "aligned")
        unknown = sum(1 for v in mapping.values() if v["status"] == "unknown")
        drifted = sum(1 for v in mapping.values() if v["status"] == "drifted")
        return {
            "total": total,
            "aligned_rate": aligned / total,
            "unknown_rate": unknown / total,
            "drifted_rate": drifted / total,
        }


def map_lis_to_catalog(
    lis_mappings: List["LisDrugMapping"], catalog_entries: List[CatalogEntry]
) -> Dict[str, Dict[str, str]]:
    """
    将LIS关联表映射到目录版本，检测 test_code 层版本漂移
    """
    # Build catalog lookup
    catalog_by_drug: Dict[str, str] = {
        e.drug_code: e.catalog_version_tag for e in catalog_entries
    }
    result: Dict[str, Dict[str, str]] = {}
    for lm in lis_mappings:
        catalog_tag = catalog_by_drug.get(lm.drug_code, "null")
        lis_tag = lm.mapping_version or "null"
        status = "aligned" if lis_tag == catalog_tag else "drifted" if lis_tag != "null" else "unknown"
        result[lm.test_code] = {
            "drug_code": lm.drug_code,
            "lis_tag": lis_tag,
            "catalog_tag": catalog_tag,
            "status": status,
        }
    return result


def cross_system_drift_report(
    lis_mappings: List["LisDrugMapping"],
    his_snapshot: HisDictSnapshot,
    catalog_entries: List[CatalogEntry],
) -> List[Dict[str, str]]:
    """
    联合HIS字典+LIS关联表输出跨系统漂移报告
    """
    lis_result = map_lis_to_catalog(lis_mappings, catalog_entries)
    his_mapper = HisDictMapper(his_snapshot, catalog_entries)
    his_drift = {d["drug_code"]: d for d in his_mapper.detect_drift()}

    cross_drift: List[Dict[str, str]] = []
    for test_code, lis_info in lis_result.items():
        if lis_info["status"] == "drifted":
            drug_code = lis_info["drug_code"]
            his_info = his_drift.get(drug_code)
            cross_drift.append({
                "test_code": test_code,
                "drug_code": drug_code,
                "lis_tag": lis_info["lis_tag"],
                "catalog_tag": lis_info["catalog_tag"],
                "his_tag": his_info["actual"] if his_info else "null",
                "drift_source": "lis" if his_info is None else "both",
            })
    return cross_drift