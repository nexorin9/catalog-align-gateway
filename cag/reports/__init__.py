"""报告生成器包"""
from .html_report import generate_html_report, generate_executive_summary
from .json_report import generate_json_report, to_oa_payload, AlignReport

__all__ = [
    "generate_html_report",
    "generate_executive_summary",
    "generate_json_report",
    "to_oa_payload",
    "AlignReport",
]