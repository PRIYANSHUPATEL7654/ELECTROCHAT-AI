from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class ProductBase(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=10)
    price: float = Field(gt=0)
    category: str = Field(min_length=2, max_length=80)
    stock: int = Field(ge=0)
    image_url: str = Field(min_length=5)
    brand: str | None = Field(None, max_length=120)
    model: str | None = Field(None, max_length=160)
    specifications: dict[str, Any] = Field(default_factory=dict)
    features: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    compatibility: list[str] = Field(default_factory=list)
    warranty: str | None = Field(None, max_length=240)
    advantages: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    availability: Literal["in_stock", "low_stock", "out_of_stock"] = "in_stock"
    low_stock_threshold: int = Field(default=5, ge=0, le=100000)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=160)
    description: str | None = Field(None, min_length=10)
    price: float | None = Field(None, gt=0)
    category: str | None = Field(None, min_length=2, max_length=80)
    stock: int | None = Field(None, ge=0)
    image_url: str | None = Field(None, min_length=5)
    brand: str | None = Field(None, max_length=120)
    model: str | None = Field(None, max_length=160)
    specifications: dict[str, Any] | None = None
    features: list[str] | None = None
    highlights: list[str] | None = None
    compatibility: list[str] | None = None
    warranty: str | None = Field(None, max_length=240)
    advantages: list[str] | None = None
    limitations: list[str] | None = None
    metadata: dict[str, Any] | None = None
    availability: Literal["in_stock", "low_stock", "out_of_stock"] | None = None
    low_stock_threshold: int | None = Field(None, ge=0, le=100000)


class ProductRead(ProductBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="before")
    @classmethod
    def map_metadata_column(cls, value):
        if hasattr(value, "metadata_json"):
            value = {
                field_name: (
                    getattr(value, "metadata_json", None)
                    if field_name == "metadata"
                    else getattr(value, field_name, None)
                )
                for field_name in cls.model_fields
            }

        # Older databases may contain NULL JSON columns even though newer
        # responses expose stable collection types. Normalize those rows at
        # the API boundary instead of requiring a destructive data migration.
        if isinstance(value, dict):
            for field_name in (
                "features",
                "highlights",
                "compatibility",
                "advantages",
                "limitations",
            ):
                if value.get(field_name) is None:
                    value[field_name] = []
            for field_name in ("specifications", "metadata"):
                if value.get(field_name) is None:
                    value[field_name] = {}
        return value


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=50)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    customer_email: EmailStr
    customer_address: str = Field(min_length=5, max_length=300)
    items: list[OrderItemCreate] = Field(min_length=1)
    idempotency_key: str | None = Field(None, min_length=8, max_length=120)


# Body accepted by PATCH /orders/{order_id}/status.
class OrderStatusUpdate(BaseModel):
    status: Literal["pending", "completed"]


class OrderItemRead(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    subtotal: float


class OrderRead(BaseModel):
    id: int
    customer_name: str
    customer_email: str
    customer_address: str
    total_amount: float
    status: str
    created_at: datetime
    items: list[OrderItemRead]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: str | None = Field(None, min_length=8, max_length=64)


class ChatResponse(BaseModel):
    answer: str
    products: list[ProductRead] = []
    suggestions: list[str] = []
    conversation_id: str | None = None


class ConversationMessageRead(BaseModel):
    role: str
    content: str
    created_at: datetime


class ConversationRead(BaseModel):
    id: str
    messages: list[ConversationMessageRead]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AdminPasswordLoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)


class UserRead(BaseModel):
    id: int
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class CartItemAdd(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=50)


class CartItemRead(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    subtotal: float


class CartRead(BaseModel):
    items: list[CartItemRead]
    total_amount: float


class CheckoutPrepare(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    customer_email: EmailStr
    customer_address: str = Field(min_length=5, max_length=300)


class CheckoutConfirm(CheckoutPrepare):
    idempotency_key: str = Field(min_length=8, max_length=120)


class CompareRequest(BaseModel):
    product_ids: list[int] = Field(min_length=2, max_length=4)
    use_case: str | None = Field(None, max_length=200)


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    content: str = Field(min_length=20, max_length=200000)
    source_type: str = Field(default="synthetic_text", min_length=3, max_length=40)
    product_id: int | None = None


class KnowledgeFileCreate(BaseModel):
    filename: str = Field(min_length=5, max_length=240)
    content_base64: str = Field(min_length=20, max_length=12000000)
    source_type: str = Field(default="uploaded_document", min_length=3, max_length=40)
    product_id: int | None = None


class KnowledgeDocumentRead(BaseModel):
    id: int
    title: str
    source_type: str
    product_id: int | None
    chunk_count: int


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    product_id: int | None = None
    top_k: int = Field(default=4, ge=1, le=8)


class AutomationJobRead(BaseModel):
    id: int
    job_type: str
    status: str
    payload: dict = Field(default_factory=dict)
    result: dict = Field(default_factory=dict)
    attempts: int
    created_at: datetime
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class AuditEventRead(BaseModel):
    id: int
    actor: str
    action: str
    resource_type: str
    resource_id: str | None
    details: dict = Field(default_factory=dict)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OutboxEventRead(BaseModel):
    id: int
    event_type: str
    aggregate_type: str
    aggregate_id: str | None
    payload: dict = Field(default_factory=dict)
    status: str
    attempts: int
    created_at: datetime
    processed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
