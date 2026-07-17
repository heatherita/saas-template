from sqlalchemy import Column, Text, Integer, String, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from utils.db import Base


class Domain(Base):
    __tablename__ = "domains"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    fullname = Column(String)
    description = Column(String)
    address = Column(String)
    city = Column(String)
    state = Column(String)
    zip = Column(String)
    country = Column(String(2), default="US")
    url = Column(String)
    email = Column(String)
    date_created = Column(DateTime)
    preview_media_asset_id = Column(String)
    support_access_allowed = Column(Boolean, default=False, nullable=False)
    slug = Column(String)
    comments = Column(String)

    memberships = relationship(
        "DomainMembers",
        back_populates="domain",
        cascade="all, delete-orphan",
        lazy="selectin",
        passive_deletes=True,
    )
    

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    fullname = Column(String)
    email = Column(String, unique=True)
    date_created = Column(DateTime)
    mfa_enabled = Column(Boolean, default=False, nullable=False)
    is_platform_admin = Column(Boolean, default=False, nullable=False)
    mfa_secret = Column(String, nullable=True)
    mfa_recovery_hashes = Column(Text, nullable=True)
    reset_token_expiry = Column(DateTime)
    email_verified = Column(Integer, nullable=False, default=0)
    failed_login_attempts = Column(Integer, nullable=False, default=0)
    lockout_until = Column(DateTime)
    reset_token = Column(String)
    status = Column(String)
    comments = Column(String)
    user_roles = relationship("UserRole", back_populates="user")
    domain_memberships = relationship(
        "DomainMembers",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",          # selectin means not lazy
    )
    
    def get_domain_membership(self, domain_name: str):
        for dm in self.domain_memberships:
            if dm.domain.name == domain_name:
                return dm
        return None
    
class DomainMembers(Base):
    __tablename__ = "domain_members"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    domain_id = Column(Integer, ForeignKey("domains.id", ondelete="CASCADE"), primary_key=True)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    # relationships to parent objects
    user = relationship("User", back_populates="domain_memberships")
    domain = relationship("Domain", back_populates="memberships", lazy="selectin")  # Not lazy. good default for API responses
    role = relationship("Role", back_populates="domain_memberships", lazy="selectin")  # Not lazy. good default for API responses

    @property
    def role_name(self) -> str:
        return self.role.name  # is a relationship to the Role object, which has a 'name' column
    
class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    scope = Column(String, nullable=False)
    description = Column(String)
    domain_memberships = relationship("DomainMembers", back_populates="role")  
    user_roles = relationship("UserRole", back_populates="role")
    
class UserRole(Base):
    __tablename__ = "user_roles"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
    user = relationship("User", back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles") 
    
