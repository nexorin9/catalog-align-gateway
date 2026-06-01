"""LIS检验项目关联映射数据模型"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class LisDrugMapping(BaseModel):
    """LIS检验项目与药品的关联映射"""
    test_code: str = Field(min_length=1)
    drug_code: str
    mapping_version: Optional[str] = None  # 允许 null
    update_timestamp: Optional[datetime] = None