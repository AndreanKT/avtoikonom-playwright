from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, field_validator


class ServiceTypeSchema(BaseModel):
    id: Any
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    featured: Optional[bool] = None
    isDefault: Optional[bool] = None


class SubscriptionTierSchema(BaseModel):
    uuid: str
    name: str
    price: Optional[Any] = None
    requestCommissionPrice: Optional[Any] = None
    carLimit: Optional[int] = None
    isDefault: Optional[bool] = None


class PartnerSchema(BaseModel):
    uuid: str
    name: str
    logo: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    location: Optional[Any] = None
    phone: Optional[str] = None
    contactPerson: Optional[str] = None
    type: Optional[str] = None
    rating: Optional[Any] = None
    featured: Optional[bool] = None
    hidden: Optional[bool] = None
    organization: Optional[Any] = None
    managers: Optional[list[Any]] = None
    serviceTypes: Optional[list[ServiceTypeSchema]] = None
    subscriptionTier: Optional[SubscriptionTierSchema] = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name must not be blank")
        return v


class PaginationMeta(BaseModel):
    limit: Optional[int] = None
    offset: Optional[int] = None
    total: Optional[int] = None


class PartnerListResponse(BaseModel):
    data: list[PartnerSchema]
    pagination: Optional[PaginationMeta] = None


class ErrorResponse(BaseModel):
    message: str
    code: Optional[int] = None
    detail: Optional[Any] = None
    errors: Optional[dict[str, Any]] = None
