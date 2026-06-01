"""国家医保局目录数据模型"""
from datetime import date
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class EffectiveDateRange(BaseModel):
    """生效日期区间"""
    effective_date: Optional[date] = None
    start: Optional[date] = None
    end: Optional[date] = None


class DriftRecord(BaseModel):
    """漂移记录"""
    drug_code: str
    expected_version: str
    actual_version: str
    drift_type: str  # ahead/behind/unknown/multi_version
    severity_score: int = Field(ge=1, le=5)


class IndicationLimit(BaseModel):
    """适应症限制"""
    indication_code: Optional[str] = None
    limit_dosage: Optional[str] = None
    limit_duration: Optional[str] = None


class ReimbursementRate(BaseModel):
    """报销比例"""
    rate: float = Field(ge=0.0, le=1.0)
    source: Optional[str] = None


class DrugItem(BaseModel):
    """药品条目"""
    drug_code: str = Field(min_length=1)
    drug_name: str
    spec: Optional[str] = None
    unit: Optional[str] = None
    reimbursement_rate: Optional[ReimbursementRate] = None
    indication_limits: Optional[List[IndicationLimit]] = None
    commercial_insurance_link: Optional[str] = None
    insurance_catalog_link: Optional[str] = None


class CatalogVersion(BaseModel):
    """目录版本"""
    version_id: str = Field(min_length=1)
    version_name: Optional[str] = None
    effective_date_range: Optional[EffectiveDateRange] = None
    published_date: Optional[date] = None
    published_by: Optional[str] = "国家医保局"
    drug_list: Optional[List[DrugItem]] = None


class CatalogEntry(BaseModel):
    """目录条目（单个药品在目录中的记录）"""
    drug_code: str = Field(min_length=1)
    drug_name: str
    catalog_version_tag: str
    spec: Optional[str] = None
    unit: Optional[str] = None
    reimbursement_category: Optional[str] = None
    reimbursement_rate: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    indication_limits: Optional[List[IndicationLimit]] = None
    commercial_insurance_link: Optional[str] = None
    effective_date_range: Optional[EffectiveDateRange] = None
    last_updated: Optional[date] = None


class CatalogEntryList(BaseModel):
    """目录JSON包装模型（支持 catalog.json 的 list wrapper）"""
    catalog_name: Optional[str] = None
    version_id: str = Field(min_length=1)
    version_name: Optional[str] = None
    published_date: Optional[date] = None
    effective_date: Optional[date] = None
    published_by: Optional[str] = "国家医保局"
    list: Optional[List[CatalogEntry]] = None

    @field_validator("version_id")
    @classmethod
    def validate_version_id(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("version_id 不能为空")
        return v.strip()