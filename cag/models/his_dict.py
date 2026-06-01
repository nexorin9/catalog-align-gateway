"""HIS药品字典数据模型"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class HisDrugEntry(BaseModel):
    """HIS药品字典条目"""
    drug_id: str = Field(min_length=1)
    drug_name: str
    spec: Optional[str] = None
    unit: Optional[str] = None
    catalog_version_tag: Optional[str] = None  # 允许 null（未同步）
    update_timestamp: Optional[datetime] = None


class HisDictSnapshot(BaseModel):
    """HIS药品字典快照"""
    snapshot_id: str = Field(min_length=1)
    hospital_code: str
    entries: List[HisDrugEntry] = Field(default_factory=list)
    snapshot_date: datetime