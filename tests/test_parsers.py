"""解析器测试"""
import pytest
from datetime import date
from cag.models import CatalogEntry, EffectiveDateRange
from cag.parsers import (
    CatalogParser,
    MultiVersionDetector,
    VersionConflictDetector,
    EffectiveScheduleSorter,
)


class TestCatalogParser:
    """测试 CatalogParser"""

    def test_parse_version_id_normalizes(self):
        sample = {"version_id": "2026a"}
        parser = CatalogParser(sample)
        assert parser.parse_version_id() == "v2026a"

    def test_parse_version_id_preserves_v(self):
        sample = {"version_id": "v2026b"}
        parser = CatalogParser(sample)
        assert parser.parse_version_id() == "v2026b"

    def test_parse_version_id_raises_on_missing(self):
        sample = {}
        parser = CatalogParser(sample)
        with pytest.raises(ValueError, match="缺少 version_id"):
            parser.parse_version_id()

    def test_parse_drug_list_deduplicates(self):
        sample = {
            "version_id": "v2026a",
            "list": [
                {"drug_code": "D001", "drug_name": "阿莫西林"},
                {"drug_code": "D001", "drug_name": "阿莫西林（重复）"},
                {"drug_code": "D002", "drug_name": "布洛芬"},
            ]
        }
        parser = CatalogParser(sample)
        drugs = parser.parse_drug_list()
        codes = [d.drug_code for d in drugs]
        assert codes.count("D001") == 1
        assert "D002" in codes

    def test_parse_effective_dates(self):
        sample = {
            "version_id": "v2026a",
            "effective_date_range": {
                "effective_date": "2026-01-01",
                "start": "2026-01-01",
                "end": "2026-12-31",
            }
        }
        parser = CatalogParser(sample)
        edr = parser.parse_effective_dates()
        assert edr.effective_date == date(2026, 1, 1)
        assert edr.start == date(2026, 1, 1)
        assert edr.end == date(2026, 12, 31)

    def test_parse_commercial_insurance_links(self):
        sample = {
            "version_id": "v2026a",
            "list": [
                {"drug_code": "D001", "drug_name": "阿莫西林", "commercial_insurance_link": "CI001"},
                {"drug_code": "D002", "drug_name": "布洛芬", "insurance_catalog_link": "CI002"},
            ]
        }
        parser = CatalogParser(sample)
        links = parser.parse_commercial_insurance_links()
        assert "CI001" in links
        assert "CI002" in links


class TestMultiVersionDetector:
    """测试 MultiVersionDetector"""

    def test_no_duplicates(self):
        entries = [
            CatalogEntry(drug_code="D001", drug_name="阿莫西林", catalog_version_tag="v2026a"),
            CatalogEntry(drug_code="D002", drug_name="布洛芬", catalog_version_tag="v2026a"),
        ]
        detector = MultiVersionDetector(entries)
        dups = detector.detect_duplicates()
        assert len(dups) == 0

    def test_detects_duplicates(self):
        entries = [
            CatalogEntry(drug_code="D001", drug_name="阿莫西林", catalog_version_tag="v2026a"),
            CatalogEntry(drug_code="D001", drug_name="阿莫西林", catalog_version_tag="v2026b"),
        ]
        detector = MultiVersionDetector(entries)
        dups = detector.detect_duplicates()
        assert "D001" in dups
        assert len(dups["D001"]) == 2


class TestVersionConflictDetector:
    """测试 VersionConflictDetector"""

    def test_no_conflict_when_single_version(self):
        entries = [
            CatalogEntry(drug_code="D001", drug_name="阿莫西林", catalog_version_tag="v2026a"),
            CatalogEntry(drug_code="D001", drug_name="阿莫西林", catalog_version_tag="v2026a"),
        ]
        detector = VersionConflictDetector(entries)
        conflicts = detector.detect_conflicts()
        assert len(conflicts) == 0

    def test_detects_multi_version_conflict(self):
        entries = [
            CatalogEntry(drug_code="D001", drug_name="阿莫西林", catalog_version_tag="v2026a"),
            CatalogEntry(drug_code="D001", drug_name="阿莫西林", catalog_version_tag="v2026b"),
        ]
        detector = VersionConflictDetector(entries)
        conflicts = detector.detect_conflicts()
        assert len(conflicts) == 1
        assert conflicts[0]["drug_code"] == "D001"
        assert "v2026a" in conflicts[0]["versions"]
        assert "v2026b" in conflicts[0]["versions"]


class TestEffectiveScheduleSorter:
    """测试 EffectiveScheduleSorter"""

    def test_sort_by_effective_date(self):
        entries = [
            CatalogEntry(
                drug_code="D001",
                drug_name="阿莫西林",
                catalog_version_tag="v2025b",
                effective_date_range=EffectiveDateRange(effective_date=date(2025, 7, 1)),
            ),
            CatalogEntry(
                drug_code="D002",
                drug_name="布洛芬",
                catalog_version_tag="v2026a",
                effective_date_range=EffectiveDateRange(effective_date=date(2026, 1, 1)),
            ),
        ]
        sorter = EffectiveScheduleSorter(entries)
        sorted_entries = sorter.sort()
        assert sorted_entries[0].catalog_version_tag == "v2025b"
        assert sorted_entries[1].catalog_version_tag == "v2026a"