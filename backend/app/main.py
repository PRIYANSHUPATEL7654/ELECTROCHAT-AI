
import logging
import hmac
import json
import time
import uuid
import zipfile
import asyncio
from functools import lru_cache

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated

from fastapi import (
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from sqlalchemy import case, or_, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .config import settings, validate_runtime_config
from .database import (
    Base,
    SessionLocal,
    ensure_compatible_schema,
    engine,
    get_db,
)
from .models import AuditEvent, AutomationJob, Cart, CartItem, Conversation, ConversationMessage, KnowledgeDocument, Order, OrderItem, OutboxEvent, Product
from .models import User
from .schemas import (
    AuthResponse,
    AuditEventRead,
    CartItemAdd,
    CartRead,
    CheckoutConfirm,
    CheckoutPrepare,
    CompareRequest,
    KnowledgeDocumentCreate,
    KnowledgeDocumentRead,
    KnowledgeFileCreate,
    KnowledgeSearchRequest,
    AutomationJobRead,
    ChatRequest,
    ChatResponse,
    ConversationMessageRead,
    ConversationRead,
    OrderCreate,
    OrderItemRead,
    OrderRead,
    OrderStatusUpdate,
    OutboxEventRead,
    ProductCreate,
    ProductRead,
    ProductUpdate,
    AdminPasswordLoginRequest,
    LoginRequest,
    RegisterRequest,
    UserRead,
)
from .auth import bearer, create_access_token, create_admin_access_token, decode_access_token, get_optional_user, hash_password, verify_password
from .auth import require_customer
from .knowledge import decode_file_content, ingest_document, ingest_file, retrieve_documents
from .seed import seed_products
from .ai import answer_chat
from .ai import explicitly_requests_conversation_context
from .ai import product_dict
from .automation import execute_low_stock_monitor, scheduler_loop
from .audit import record_audit
from .outbox import enqueue_event
from .notification import preview_pending_events


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_runtime_config()
    Base.metadata.create_all(bind=engine)
    ensure_compatible_schema()

    db = SessionLocal()

    try:
        seed_products(db)

    finally:
        db.close()

    stop_event = asyncio.Event()
    scheduler = None
    if settings.automation_enabled:
        scheduler = asyncio.create_task(
            scheduler_loop(stop_event, settings.automation_interval_seconds)
        )

    try:
        yield
    finally:
        stop_event.set()
        if scheduler:
            await scheduler


app = FastAPI(
    title="ElectroChat AI API",
    version="1.0.0",
    lifespan=lifespan,
)


_rate_limit_buckets: dict[tuple[str, str], list[float]] = {}
_rate_limited_paths = {
    "/chat",
    "/auth/login",
    "/auth/admin/login",
    "/auth/register",
    "/auth/admin/token",
    "/knowledge/documents",
    "/knowledge/files",
}


@app.middleware("http")
async def request_rate_limiter(request: Request, call_next):
    if settings.rate_limit_enabled and request.url.path in _rate_limited_paths:
        now = time.time()
        client = request.client.host if request.client else "unknown"
        bucket_key = (client, request.url.path)
        bucket = [timestamp for timestamp in _rate_limit_buckets.get(bucket_key, []) if now - timestamp < 60]
        request_limit = min(settings.rate_limit_per_minute, 5) if request.url.path == "/auth/admin/login" else settings.rate_limit_per_minute
        if len(bucket) >= request_limit:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please retry shortly."},
                headers={"Retry-After": "60"},
            )
        bucket.append(now)
        _rate_limit_buckets[bucket_key] = bucket

    return await call_next(request)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    if settings.security_headers_enabled:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
    return response


@app.middleware("http")
async def request_correlation(request: Request, call_next):
    incoming = request.headers.get("X-Request-ID", "")
    request_id = (
        incoming
        if 1 <= len(incoming) <= 64 and incoming.replace("-", "").isalnum()
        else uuid.uuid4().hex
    )
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in settings.cors_allowed_origins.split(",")
        if origin.strip()
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def require_admin(
    x_admin_key: Annotated[str | None, Header()] = None,
    credentials = Depends(bearer),
) -> None:

    if x_admin_key and hmac.compare_digest(x_admin_key, settings.admin_api_key):
        return
    if credentials and credentials.scheme.lower() == "bearer":
        payload = decode_access_token(credentials.credentials)
        if payload and payload.get("sub") == "admin" and payload.get("role") == "admin":
            return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing admin credentials")


def product_query(
    db: Session,
    search: str | None = None,
    category: str | None = None,
    limit: int | None = None,
    offset: int = 0,
) -> list[Product]:

    stmt = select(Product).order_by(Product.id)

    if search:
        term = f"%{search.strip()}%"

        stmt = stmt.where(
            or_(
                Product.name.ilike(term),
                Product.description.ilike(term),
                Product.category.ilike(term),
            )
        )

    if category:
        stmt = stmt.where(
            Product.category.ilike(category.strip())
        )

    if offset:
        stmt = stmt.offset(offset)
    if limit is not None:
        stmt = stmt.limit(limit)

    products = list(db.scalars(stmt).all())
    for product in products:
        threshold = product.low_stock_threshold or 5
        product.availability = (
            "out_of_stock" if product.stock <= 0
            else "low_stock" if product.stock <= threshold
            else "in_stock"
        )
    return products


def product_payload(payload) -> dict:
    values = payload.model_dump(exclude_unset=True)
    if "metadata" in values:
        values["metadata_json"] = values.pop("metadata")
    return values


def normalized_order_status(order: Order) -> str:
    return (
        "completed"
        if order.status == "completed"
        else "pending"
    )


def utc_datetime(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def order_to_read(order: Order) -> OrderRead:

    return OrderRead(
        id=order.id,
        customer_name=order.customer_name,
        customer_email=order.customer_email,
        customer_address=order.customer_address,
        total_amount=order.total_amount,
        status=normalized_order_status(order),
        created_at=utc_datetime(order.created_at),
        items=[
            OrderItemRead(
                product_id=item.product_id,
                product_name=item.product.name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=round(
                    item.unit_price * item.quantity,
                    2,
                ),
            )
            for item in order.items
        ],
    )


def cart_to_read(cart: Cart) -> CartRead:
    items = [
        {
            "product_id": item.product_id,
            "product_name": item.product.name,
            "quantity": item.quantity,
            "unit_price": item.product.price,
            "subtotal": round(item.product.price * item.quantity, 2),
        }
        for item in cart.items
    ]
    return CartRead(
        items=items,
        total_amount=round(sum(item["subtotal"] for item in items), 2),
    )


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if not cart:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()
    return cart


def create_order_for_user(
    db: Session,
    payload: OrderCreate,
    user_id: int | None = None,
) -> Order:
    if payload.idempotency_key:
        existing = db.scalar(
            select(Order).where(Order.idempotency_key == payload.idempotency_key)
        )
        if existing:
            return existing

    ids = [item.product_id for item in payload.items]
    products = {
        product.id: product
        for product in db.scalars(select(Product).where(Product.id.in_(ids))).all()
    }
    if len(products) != len(set(ids)):
        raise HTTPException(400, "One or more products do not exist")

    order = Order(
        customer_name=payload.customer_name,
        customer_email=str(payload.customer_email),
        customer_address=payload.customer_address,
        total_amount=0,
        status="pending",
        user_id=user_id,
        idempotency_key=payload.idempotency_key,
    )
    total = 0.0
    for item in payload.items:
        product = products[item.product_id]
        if product.stock < item.quantity:
            raise HTTPException(
                400,
                f"Not enough stock for {product.name}; available: {product.stock}",
            )
        product.stock -= item.quantity
        total += product.price * item.quantity
        order.items.append(
            OrderItem(
                product_id=product.id,
                quantity=item.quantity,
                unit_price=product.price,
            )
        )
    order.total_amount = round(total, 2)
    db.add(order)
    db.flush()
    enqueue_event(
        db,
        event_type="order.created",
        aggregate_type="order",
        aggregate_id=order.id,
        payload={"customer_email": order.customer_email, "total_amount": order.total_amount},
    )
    return order


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "electronics-chatbot-store",
    }


def _latest_outbox_id() -> int:
    with SessionLocal() as db:
        latest = db.scalar(select(OutboxEvent.id).order_by(OutboxEvent.id.desc()).limit(1))
        return int(latest or 0)


def _outbox_changes(after_id: int) -> list[tuple[int, str]]:
    with SessionLocal() as db:
        rows = db.execute(
            select(OutboxEvent.id, OutboxEvent.event_type)
            .where(OutboxEvent.id > after_id)
            .order_by(OutboxEvent.id)
            .limit(100)
        ).all()
        return [(int(event_id), str(event_type)) for event_id, event_type in rows]


@app.get("/events")
async def store_events(request: Request):
    """Stream non-sensitive change signals backed by the shared SQL outbox."""
    last_event_id = request.headers.get("last-event-id", "")
    if last_event_id.isdecimal():
        cursor = int(last_event_id)
    else:
        cursor = await asyncio.to_thread(_latest_outbox_id)

    async def stream():
        nonlocal cursor
        last_heartbeat = time.monotonic()
        # The ready event lets clients resync once the stream is established,
        # closing the small race between their initial HTTP read and subscription.
        yield f"id: {cursor}\nevent: ready\ndata: {{}}\n\n"
        while not await request.is_disconnected():
            rows = await asyncio.to_thread(_outbox_changes, cursor)
            if rows:
                for event_id, event_type in rows:
                    cursor = event_id
                    if event_type.startswith("product."):
                        change = {"catalog": True, "orders": False}
                    elif event_type.startswith("order."):
                        # Ordering changes inventory as well as the order list.
                        change = {"catalog": True, "orders": True}
                    else:
                        # Advance the resume cursor without broadcasting unrelated
                        # job, notification, or audit payloads.
                        yield f"id: {cursor}\n\n"
                        continue
                    yield (
                        f"id: {cursor}\nevent: store_changed\n"
                        f"data: {json.dumps(change, separators=(',', ':'))}\n\n"
                    )
                continue

            if time.monotonic() - last_heartbeat >= 15:
                yield ": keep-alive\n\n"
                last_heartbeat = time.monotonic()
            await asyncio.sleep(1)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/ready")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Readiness database check failed")
        raise HTTPException(503, "Database is not ready") from exc
    return {
        "status": "ready",
        "database": "ok",
        "service": "electronics-chatbot-store",
    }


@app.post("/conversations", response_model=ConversationRead, status_code=201)
def create_conversation(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    conversation = Conversation(
        id=uuid.uuid4().hex,
        user_id=user.id if user else None,
    )
    db.add(conversation)
    db.commit()
    return ConversationRead(id=conversation.id, messages=[])


@app.get("/conversations/{conversation_id}", response_model=ConversationRead)
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    conversation = db.get(Conversation, conversation_id)
    if not conversation or (
        conversation.user_id is not None
        and (not user or conversation.user_id != user.id)
    ):
        raise HTTPException(404, "Conversation not found")
    return ConversationRead(
        id=conversation.id,
        messages=[
            ConversationMessageRead(
                role=message.role,
                content=message.content,
                created_at=utc_datetime(message.created_at),
            )
            for message in conversation.messages
        ],
    )


@app.post("/auth/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists")
    user = User(email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return AuthResponse(access_token=create_access_token(user), user=user)


@app.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return AuthResponse(access_token=create_access_token(user), user=user)


@app.get("/auth/me", response_model=UserRead)
def get_my_account(current_user: User = Depends(require_customer)):
    """Return the signed-in customer's public account details."""
    return current_user


@lru_cache(maxsize=1)
def configured_admin_password_hash() -> str | None:
    if not settings.admin_password:
        return None
    return hash_password(settings.admin_password)


@app.post("/auth/admin/login")
def admin_password_login(payload: AdminPasswordLoginRequest):
    """Authenticate the dashboard with credentials kept in server environment."""
    password_hash = configured_admin_password_hash()
    password_ok = bool(password_hash) and verify_password(payload.password, password_hash)
    if not password_ok:
        if not password_hash:
            raise HTTPException(503, "Admin password login is not configured on the server")
        raise HTTPException(401, "Invalid admin password")
    return {
        "access_token": create_admin_access_token(),
        "token_type": "bearer",
        "role": "admin",
        "expires_in_minutes": settings.auth_token_minutes,
    }


@app.post("/auth/admin/token", dependencies=[Depends(require_admin)])
def issue_admin_token():
    """Exchange the configured admin API key for a short-lived admin role token."""
    return {
        "access_token": create_admin_access_token(),
        "token_type": "bearer",
        "role": "admin",
        "expires_in_minutes": settings.auth_token_minutes,
    }


@app.get("/products", response_model=list[ProductRead])
def list_products(
    db: Session = Depends(get_db),
    search: str | None = Query(None, max_length=100),
    category: str | None = Query(None, max_length=80),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return product_query(db, search, category, limit=limit, offset=offset)


@app.get("/products/{product_id}", response_model=ProductRead)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(404, "Product not found")

    return product


@app.post("/products/compare")
def compare_products(payload: CompareRequest, db: Session = Depends(get_db)):
    unique_ids = list(dict.fromkeys(payload.product_ids))
    products = list(
        db.scalars(select(Product).where(Product.id.in_(unique_ids))).all()
    )
    product_map = {product.id: product for product in products}
    ordered = [product_map[product_id] for product_id in unique_ids if product_id in product_map]
    if len(ordered) < 2:
        raise HTTPException(400, "At least two existing products are required")

    attributes = sorted({
        key
        for product in ordered
        for key in (product.specifications or {}).keys()
    })
    rows = [
        {
            "attribute": attribute.replace("_", " ").title(),
            "values": {
                product.name: (product.specifications or {}).get(attribute, "Not available")
                for product in ordered
            },
        }
        for attribute in attributes
    ]
    return {
        "use_case": payload.use_case,
        "products": [product_dict(product) for product in ordered],
        "comparison": rows,
        "missing_data_note": (
            "Comparison values marked 'Not available' are absent from the catalog; "
            "the assistant must not infer them."
        ),
    }


@app.post("/knowledge/documents", response_model=KnowledgeDocumentRead, status_code=201, dependencies=[Depends(require_admin)])
def create_knowledge_document(payload: KnowledgeDocumentCreate, db: Session = Depends(get_db)):
    document = ingest_document(db, title=payload.title, content=payload.content, source_type=payload.source_type, product_id=payload.product_id)
    record_audit(db, actor="admin", action="knowledge_create", resource_type="knowledge_document", resource_id=document.id, details={"title": document.title, "source_type": document.source_type})
    db.commit()
    return KnowledgeDocumentRead(id=document.id, title=document.title, source_type=document.source_type, product_id=document.product_id, chunk_count=len(document.chunks))


@app.post("/knowledge/files", response_model=KnowledgeDocumentRead, status_code=201, dependencies=[Depends(require_admin)])
def create_knowledge_file(payload: KnowledgeFileCreate, db: Session = Depends(get_db)):
    try:
        document = ingest_file(
            db,
            filename=payload.filename,
            content=decode_file_content(payload.content_base64),
            source_type=payload.source_type,
            product_id=payload.product_id,
        )
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
        raise HTTPException(422, str(exc)) from exc
    record_audit(db, actor="admin", action="knowledge_file_upload", resource_type="knowledge_document", resource_id=document.id, details={"filename": payload.filename, "source_type": payload.source_type})
    db.commit()
    return KnowledgeDocumentRead(id=document.id, title=document.title, source_type=document.source_type, product_id=document.product_id, chunk_count=len(document.chunks))


@app.post("/knowledge/retrieve")
def search_knowledge(payload: KnowledgeSearchRequest, db: Session = Depends(get_db)):
    return {"query": payload.query, "results": retrieve_documents(db, payload.query, product_id=payload.product_id, top_k=payload.top_k)}


@app.post("/automation/low-stock/run", response_model=AutomationJobRead, dependencies=[Depends(require_admin)])
def run_low_stock_workflow(db: Session = Depends(get_db)):
    job = execute_low_stock_monitor(db)
    record_audit(db, actor="admin", action="automation_run", resource_type="automation_job", resource_id=job.id, details={"job_type": job.job_type, "status": job.status})
    db.commit()
    return job


@app.get(
    "/notifications/events",
    response_model=list[OutboxEventRead],
    dependencies=[Depends(require_admin)],
)
def list_notification_events(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return list(
        db.scalars(
            select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).offset(offset).limit(limit)
        ).all()
    )


@app.post(
    "/notifications/preview",
    response_model=list[OutboxEventRead],
    dependencies=[Depends(require_admin)],
)
def preview_notifications(
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
):
    """Run the local no-send lifecycle preview for pending events."""
    return preview_pending_events(db, limit=limit)


@app.get("/automation/scheduler/status", dependencies=[Depends(require_admin)])
def automation_scheduler_status():
    return {
        "enabled": settings.automation_enabled,
        "interval_seconds": settings.automation_interval_seconds,
        "mode": "local_background_task" if settings.automation_enabled else "on_demand_only",
    }


@app.get("/automation/jobs", response_model=list[AutomationJobRead], dependencies=[Depends(require_admin)])
def list_automation_jobs(db: Session = Depends(get_db), limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    return list(db.scalars(select(AutomationJob).order_by(AutomationJob.created_at.desc()).offset(offset).limit(limit)).all())


@app.get("/audit/events", response_model=list[AuditEventRead], dependencies=[Depends(require_admin)])
def list_audit_events(db: Session = Depends(get_db), limit: int = Query(default=50, ge=1, le=200), offset: int = Query(0, ge=0)):
    return list(db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).offset(offset).limit(limit)).all())


@app.get("/analytics/overview", dependencies=[Depends(require_admin)])
def analytics_overview(db: Session = Depends(get_db)):
    products = list(db.scalars(select(Product)).all())
    orders = list(db.scalars(select(Order)).all())
    return {
        "products": {"count": len(products), "inventory_units": sum(product.stock for product in products)},
        "orders": {
            "count": len(orders),
            "pending": sum(order.status != "completed" for order in orders),
            "completed": sum(order.status == "completed" for order in orders),
            "revenue": round(sum(order.total_amount for order in orders), 2),
        },
        "catalog_categories": sorted({product.category for product in products}),
    }


@app.post(
    "/products",
    response_model=ProductRead,
    status_code=201,
    dependencies=[Depends(require_admin)],
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
):
    product = Product(**product_payload(payload))

    db.add(product)
    db.flush()
    enqueue_event(
        db,
        event_type="product.created",
        aggregate_type="product",
        aggregate_id=product.id,
    )
    record_audit(db, actor="admin", action="product_create", resource_type="product", resource_id=product.id, details={"name": product.name})
    db.commit()
    db.refresh(product)

    return product


@app.put(
    "/products/{product_id}",
    response_model=ProductRead,
    dependencies=[Depends(require_admin)],
)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(404, "Product not found")

    for key, value in product_payload(payload).items():
        setattr(product, key, value)

    enqueue_event(
        db,
        event_type="product.updated",
        aggregate_type="product",
        aggregate_id=product.id,
    )
    record_audit(db, actor="admin", action="product_update", resource_type="product", resource_id=product.id, details={"fields": list(product_payload(payload).keys())})
    db.commit()
    db.refresh(product)

    return product


@app.delete(
    "/products/{product_id}",
    dependencies=[Depends(require_admin)],
)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(404, "Product not found")

    enqueue_event(
        db,
        event_type="product.deleted",
        aggregate_type="product",
        aggregate_id=product.id,
    )
    record_audit(db, actor="admin", action="product_delete", resource_type="product", resource_id=product.id, details={"name": product.name})
    db.delete(product)
    db.commit()

    return {
        "message": "Product deleted",
        "id": product_id,
    }


@app.post(
    "/orders",
    response_model=OrderRead,
    status_code=201,
)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    order = create_order_for_user(db, payload, user_id=user.id if user else None)
    db.commit()
    db.refresh(order)

    return order_to_read(order)


@app.get("/cart", response_model=CartRead)
def get_cart(user: User = Depends(require_customer), db: Session = Depends(get_db)):
    cart = get_or_create_cart(db, user)
    db.commit()
    return cart_to_read(cart)


@app.post("/cart/items", response_model=CartRead)
def add_cart_item(
    payload: CartItemAdd,
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    product = db.get(Product, payload.product_id)
    if not product:
        raise HTTPException(404, "Product not found")
    cart = get_or_create_cart(db, user)
    item = next((value for value in cart.items if value.product_id == product.id), None)
    next_quantity = (item.quantity if item else 0) + payload.quantity
    if next_quantity > product.stock:
        raise HTTPException(400, f"Only {product.stock} units are available")
    if item:
        item.quantity = next_quantity
    else:
        cart.items.append(CartItem(product_id=product.id, quantity=payload.quantity))
    db.commit()
    db.refresh(cart)
    return cart_to_read(cart)


@app.delete("/cart/items/{product_id}", response_model=CartRead)
def remove_cart_item(
    product_id: int,
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    cart = get_or_create_cart(db, user)
    item = next((value for value in cart.items if value.product_id == product_id), None)
    if item:
        db.delete(item)
        db.commit()
    return cart_to_read(cart)


@app.post("/checkout/prepare", response_model=CartRead)
def prepare_checkout(
    payload: CheckoutPrepare,
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    cart = get_or_create_cart(db, user)
    if not cart.items:
        raise HTTPException(400, "Your cart is empty")
    for item in cart.items:
        if item.quantity > item.product.stock:
            raise HTTPException(400, f"Not enough stock for {item.product.name}")
    return cart_to_read(cart)


@app.post("/checkout/confirm", response_model=OrderRead, status_code=201)
def confirm_checkout(
    payload: CheckoutConfirm,
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    existing = db.scalar(
        select(Order).where(Order.idempotency_key == payload.idempotency_key)
    )
    if existing:
        return order_to_read(existing)
    cart = get_or_create_cart(db, user)
    if not cart.items:
        raise HTTPException(400, "Your cart is empty")
    order = create_order_for_user(
        db,
        OrderCreate(
            customer_name=payload.customer_name,
            customer_email=payload.customer_email,
            customer_address=payload.customer_address,
            items=[
                {"product_id": item.product_id, "quantity": item.quantity}
                for item in cart.items
            ],
            idempotency_key=payload.idempotency_key,
        ),
        user_id=user.id,
    )
    cart.items.clear()
    db.commit()
    db.refresh(order)
    return order_to_read(order)


@app.get(
    "/orders",
    response_model=list[OrderRead],
    dependencies=[Depends(require_admin)],
)
def list_orders(
    db: Session = Depends(get_db),
    status_filter: str | None = Query(
        None,
        alias="status",
        pattern="^(pending|completed)$",
    ),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    priority = case(
        (Order.status == "completed", 1),
        else_=0,
    )

    stmt = select(Order)

    if status_filter == "pending":
        stmt = stmt.where(
            Order.status != "completed"
        )

    elif status_filter == "completed":
        stmt = stmt.where(
            Order.status == "completed"
        )

    orders = db.scalars(
        stmt.order_by(
            priority,
            Order.created_at.desc(),
        ).offset(offset).limit(limit)
    ).all()

    return [
        order_to_read(order)
        for order in orders
    ]


@app.get("/orders/me", response_model=list[OrderRead])
def list_my_orders(
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    orders = db.scalars(
        select(Order)
        .where(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [order_to_read(order) for order in orders]


@app.get("/orders/me/{order_id}", response_model=OrderRead)
def get_my_order(
    order_id: int,
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == current_user.id)
    )
    if not order:
        raise HTTPException(404, "Order not found")
    return order_to_read(order)


@app.patch(
    "/orders/{order_id}/status",
    response_model=OrderRead,
    dependencies=[Depends(require_admin)],
)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
):
    order = db.get(Order, order_id)

    if not order:
        raise HTTPException(404, "Order not found")

    order.status = payload.status

    enqueue_event(
        db,
        event_type="order.status_changed",
        aggregate_type="order",
        aggregate_id=order.id,
        payload={"status": payload.status},
    )
    record_audit(db, actor="admin", action="order_status_update", resource_type="order", resource_id=order.id, details={"status": payload.status})
    db.commit()
    db.refresh(order)

    return order_to_read(order)


@app.delete(
    "/orders/{order_id}",
    dependencies=[Depends(require_admin)],
)
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
):
    order = db.get(Order, order_id)

    if not order:
        raise HTTPException(404, "Order not found")

    if normalized_order_status(order) == "pending":
        for item in order.items:
            item.product.stock += item.quantity

    enqueue_event(
        db,
        event_type="order.deleted",
        aggregate_type="order",
        aggregate_id=order.id,
        payload={"status": order.status},
    )
    record_audit(db, actor="admin", action="order_delete", resource_type="order", resource_id=order.id, details={"status": order.status})
    db.delete(order)
    db.commit()

    return {
        "message": "Order deleted",
        "id": order_id,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    started = time.perf_counter()

    conversation = None
    if payload.conversation_id:
        conversation = db.get(Conversation, payload.conversation_id)
        if not conversation or (
            conversation.user_id is not None
            and (not user or conversation.user_id != user.id)
        ):
            raise HTTPException(404, "Conversation not found")
    else:
        conversation = Conversation(
            id=uuid.uuid4().hex,
            user_id=user.id if user else None,
        )
        db.add(conversation)
        db.flush()

    recent_messages = conversation.messages[-6:]
    use_conversation_context = explicitly_requests_conversation_context(payload.message)
    contextual_message = payload.message
    if recent_messages and use_conversation_context:
        history = "\n".join(
            f"{message.role}: {message.content}"
            for message in recent_messages
        )
        contextual_message = f"Recent conversation:\n{history}\nCurrent request: {payload.message}"

    prior_product_ids = next(
        (
            message.product_ids
            for message in reversed(recent_messages)
            if message.role == "assistant" and message.product_ids
        ),
        [],
    )
    if not use_conversation_context:
        prior_product_ids = []
    normalized_message = payload.message.lower()
    if use_conversation_context and prior_product_ids and any(term in normalized_message for term in ("cheaper", "lowest price", "cheapest")):
        prior_products = list(db.scalars(select(Product).where(Product.id.in_(prior_product_ids))).all())
        chosen = min(prior_products, key=lambda product: product.price) if prior_products else None
        if chosen:
            answer = (
                f"The cheaper option from the products we just discussed is {chosen.name} "
                f"at ₹{chosen.price:,.0f}, with {chosen.stock} units in stock."
            )
            product_ids = [chosen.id]
        else:
            answer, product_ids = answer_chat(db, payload.message, contextual_message)
    elif use_conversation_context and prior_product_ids and any(term in normalized_message for term in ("expensive", "highest price", "highest priced", "costliest", "most expensive")):
        prior_products = list(db.scalars(select(Product).where(Product.id.in_(prior_product_ids))).all())
        chosen = max(prior_products, key=lambda product: product.price) if prior_products else None
        if chosen:
            answer = (
                f"The most expensive option from the products we just discussed is {chosen.name} "
                f"at ₹{chosen.price:,.0f}, with {chosen.stock} units in stock."
            )
            product_ids = [chosen.id]
        else:
            answer, product_ids = answer_chat(db, payload.message, contextual_message)
    else:
        answer, product_ids = answer_chat(db, payload.message, contextual_message)

    conversation.messages.append(
        ConversationMessage(role="user", content=payload.message)
    )
    conversation.messages.append(
        ConversationMessage(role="assistant", content=answer, product_ids=product_ids)
    )
    conversation.updated_at = datetime.now(timezone.utc)
    db.commit()

    # Fetch all matching product records in one query.
    if product_ids:
        unique_ids = list(dict.fromkeys(product_ids))

        product_rows = db.scalars(
            select(Product).where(
                Product.id.in_(unique_ids)
            )
        ).all()

        product_map = {
            product.id: product
            for product in product_rows
        }

        products = [
            product_map[product_id]
            for product_id in unique_ids
            if product_id in product_map
        ]

    else:
        products = []

    logger.info(
        "Chat endpoint completed in %.2f seconds",
        time.perf_counter() - started,
    )

    return ChatResponse(
        answer=answer,
        products=products,
        conversation_id=conversation.id,
        suggestions=[
            "Show budget options",
            "What laptops are in stock?",
            "Compare two laptops",
        ],
    )
