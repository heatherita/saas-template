# auth_providers/base.py
from datetime import datetime
from fastapi import Request, HTTPException, status
from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field
from models.db_models import User
from sqlalchemy.orm import Session

class UserIn(BaseModel):
    identifier: str
    password: str

    
class DomainRole(str, Enum):
    domain_admin = "domain_admin"
    domain_member = "domain_member"
    domain_viewer = "domain_viewer"

class PlatformRole(str, Enum):
    platform_admin = "platform_admin"
    
    
class DomainIn(BaseModel):
    domain_name: str
    fullname: str | None = None
    description: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    email: EmailStr | None = None
    url: str | None = None
    
class RegisterIn(BaseModel):
    username: str          # username or unique id you use to log in
    password: str
    email: EmailStr | None = None
    fullname: str | None = None
    domain_name: str | None = None
    url: str | None = Field(default=None, max_length=2048)
    role_name: str | None = Field(
        default=None,
        description="Requested domain role (admin-only override)"
    )
    
class DomainOut(BaseModel):
    id: int
    name: str
    fullname: str | None = None
    description: str | None = None

    model_config = {"from_attributes": True}

   
class DomainMembershipOut(BaseModel):
    domain_id: int              # membership id (or keep domain_id if you prefer)
    role: DomainRole = Field(validation_alias="role_name")
    domain: DomainOut    # nested domain info
    model_config = {"from_attributes": True}
    
class UserOut(BaseModel):
    # username: str
    id: int
    username: str
    email: str
    fullname: str | None = None
    status: str | None = None
    mfa_enabled: bool
    is_platform_admin: bool
    date_created: datetime | None = None
    domains: list[DomainMembershipOut] = Field(default_factory=list)
    model_config = {"from_attributes": True}    

class UserOutDomain(UserOut):
    domains: list[DomainMembershipOut] = Field(default_factory=list)
    model_config = {"from_attributes": True}
     
    
class WorkerJobStatusEnum(str, Enum):
    queued = "queued"
    running = "running"
    done = "done"
    failed = "failed"
    
class WorkerJobEnum(str, Enum):
    ingest = "ingest"
    ocr = "ocr"
    sync = "sync"
    index = "index"
    cleanup = "cleanup"
    

class StatusEnum(str, Enum):
    pending = "pending"
    active = "active"
    inactive = "inactive"
    disabled = "disabled"


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class AccessToken(BaseModel):
    access_token: str

class RefreshToken(BaseModel):
    refresh_token: str

class ResetRequest(BaseModel): identifier: str

class ResetConfirm(BaseModel): token: str; new_password: str

class VerifyMFARequest(BaseModel):
    challenge_id: str
    code: str
    identifier: str  # optional if you want to double-check user

class ResendMFARequest(BaseModel):
    challenge_id: str

class AuthProvider:
    # async def authenticate(self, user_in: UserIn, db: Session) -> Optional[str]:
    #     raise NotImplementedError

    def require_mfa(self, user) -> bool:
        pass  # Optional

    def get_user(self, token: str, db: Session) -> Optional[UserOut]:
        pass  # Optional


    def logout(self, token: str) -> None:
        pass  # Optional

    def refresh_token(self, token: str) -> Token:
        pass  # Optional

    def authenticate_identifier(self, user_in: UserIn, db: Session) -> Optional[str]:
        pass  # Optional


class ContactIn(BaseModel):
    name: str = Field(..., max_length=120)
    email: EmailStr
    subject: str = Field(..., max_length=200)
    message: str = Field(..., max_length=5000)
    hp: str | None = None  # honeypot (should be blank)


class QuestionRequest(BaseModel):
    domain_name: str
    question: str


class DomainCreateRequest(BaseModel):
    domain_config: DomainIn
    users_config: list[RegisterIn] | None = None  # initial users to add
    prompt: str | None = None  # initial prompt template


class DomainPreviewMediaUpdate(BaseModel):
    asset_id: str = Field(..., min_length=1, max_length=80)


class UserUpdateRequest(BaseModel):
    identifier: str | None = None          # target user; None => self
    domain_name: str | None = None
    role_name: str | None = None
    status: str | None = None


class VendorUpdate(BaseModel):
    vendor: str
    vendor_alias: str | None = None
    active: bool = True


class ServiceTypeUpdate(BaseModel):
    name: str
    description: str | None = None

class CategoryUpdate(BaseModel):
    name: str
