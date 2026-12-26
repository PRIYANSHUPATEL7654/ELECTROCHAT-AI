
import json
import logging
import re
import time
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from google import genai
from google.genai import types

from .config import settings
from .collection import CATEGORY_ALIASES as COLLECTION_ALIASES
from .database import SessionLocal
from .models import Product
from .knowledge import retrieve_documents


logger = logging.getLogger(__name__)

# Keep the total request inside the storefront's 30-second client budget. The
# SDK defaults to several retries, which made an unavailable Gemini endpoint
# delay the deterministic catalog fallback for nearly a minute.
GEMINI_TIMEOUT_SECONDS = 4
MAX_INTERACTION_ROUNDS = 3


TOOLS = [
    {
        "type": "function",
        "name": "search_products",
        "description": (
            "Search and filter the live electronics catalog. "
            "Always use this for product recommendations, prices, stock, "
            "category, use-case, or budget questions. "
            "Use price_desc for decreasing/highest-to-lowest price order "
            "and price_asc for increasing/lowest-to-highest price order."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "category": {"type": "string"},
                "max_price": {"type": "number"},
                "min_stock": {"type": "integer"},
                "sort_by": {
                    "type": "string",
                    "enum": [
                        "relevance",
                        "price_asc",
                        "price_desc",
                        "stock_desc",
                    ],
                },
                "limit": {"type": "integer"},
            },
        },
    },
    {
        "type": "function",
        "name": "get_product",
        "description": "Retrieve the complete record for one named product or product ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "integer"},
                "product_name": {"type": "string"},
            },
        },
    },
    {
        "type": "function",
        "name": "compare_products",
        "description": "Retrieve multiple matching product records for a comparison.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                }
            },
            "required": ["product_ids"],
        },
    },
]


CATEGORY_ALIASES = {
    **COLLECTION_ALIASES,
    "phone": "Phones",
    "phones": "Phones",
    "mobile": "Phones",
    "mobiles": "Phones",
    "smartphone": "Phones",
    "smartphones": "Phones",
    "laptop": "Laptops",
    "laptops": "Laptops",
    "headphone": "Headphones",
    "headphones": "Headphones",
    "earbud": "Earbuds",
    "earbuds": "Earbuds",
    "smartwatch": "Smartwatches",
    "smartwatches": "Smartwatches",
    "watch": "Smartwatches",
    "watches": "Smartwatches",
    "smart watch": "Smartwatches",
    "smart watches": "Smartwatches",
    "camera": "Cameras",
    "cameras": "Cameras",
    "accessory": "Accessories",
    "accessories": "Accessories",
    "power bank": "Accessories",
    "power banks": "Accessories",
    "powerbank": "Accessories",
    "powerbanks": "Accessories",
}


CATEGORY_PATTERN = re.compile(
    r"(?<![a-z])(?:" + "|".join(re.escape(alias) for alias in sorted(CATEGORY_ALIASES, key=len, reverse=True)) + r")(?![a-z])",
    flags=re.IGNORECASE,
)


def category_matches(message: str) -> list[re.Match]:
    matches = []
    for match in CATEGORY_PATTERN.finditer(message):
        # Product compatibility is a constraint on the current item, not a
        # second request. Example: "best watch that connects to any phone".
        prefix = message[max(0, match.start() - 48):match.start()]
        if CATEGORY_ALIASES[match.group().lower()] == "Phones" and re.search(
            r"(?:connect(?:s|ed)?|compatible|works?)\s+(?:to|with)\s+(?:any|most|all)?\s*$",
            prefix,
            re.IGNORECASE,
        ):
            continue
        # A laptop with SSD storage is one request, whereas "laptop and SSD"
        # asks for two different products.
        if matches and CATEGORY_ALIASES[match.group().lower()] == "Storage":
            between = message[matches[-1].end():match.start()]
            if not re.search(r",|\band\b|\balso\b", between, re.IGNORECASE):
                continue
        matches.append(match)
    return matches


def detect_category(message: str) -> str | None:
    matches = category_matches(message)
    return CATEGORY_ALIASES[matches[0].group().lower()] if matches else None


def detect_sort_order(message: str) -> str:
    normalized = message.lower()

    descending_terms = (
        "decreasing",
        "descending",
        "highest price",
        "highest priced",
        "costliest",
        "costliest first",
        "highest to lowest",
        "high to low",
        "most expensive",
        "expensive first",
        "budget descending",
        "price descending",
    )

    ascending_terms = (
        "increasing",
        "ascending",
        "lowest price",
        "lowest priced",
        "cheapest priced",
        "lowest to highest",
        "low to high",
        "cheapest",
        "affordable first",
        "budget ascending",
        "price ascending",
    )

    if any(term in normalized for term in descending_terms):
        return "price_desc"

    if any(term in normalized for term in ascending_terms):
        return "price_asc"

    return "relevance"


def split_multi_intent_request(message: str) -> list[str]:
    """Split independent catalog clauses around category anchors.

    Users commonly combine clauses with commas and a final ``and``:
    ``highest priced phone, lowest priced laptop, best camera and watch``.
    Splitting the whole sentence on conjunctions loses the category context
    when one chunk contains several comma-separated clauses. Instead, each
    recognized category starts a clause at the nearest comma/conjunction before
    it. A single-category request remains untouched, so constraints such as
    ``phones in stock and under 30000`` still behave as one query.
    """
    normalized = message.strip()
    matches = category_matches(normalized)
    if len(matches) < 2:
        return [normalized]

    starts = [0]
    for match in matches[1:]:
        prefix = normalized[:match.start()]
        delimiters = list(re.finditer(r"(?:,|\band\b|\balso\b)", prefix, flags=re.IGNORECASE))
        if delimiters:
            starts.append(delimiters[-1].end())
        else:
            starts.append(match.start())

    # A descriptive category mention can share the same clause boundary as
    # the requested product (e.g. "watch ... connects to any phone"). Keep
    # the first product category for that clause and collapse duplicate starts.
    starts = list(dict.fromkeys(starts))

    clauses: list[str] = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(normalized)
        clause = normalized[start:end].strip(" ,")
        clause = re.sub(r"^(?:and|also)\s+", "", clause, flags=re.IGNORECASE)
        clause = re.sub(r"\s+(?:and|also)$", "", clause, flags=re.IGNORECASE)
        if clause and detect_category(clause):
            clauses.append(clause)

    return clauses if len(clauses) > 1 else [normalized]


def explicitly_requests_conversation_context(message: str) -> bool:
    """Return true only when the user explicitly points to prior context."""
    normalized = message.lower()
    return any(
        phrase in normalized
        for phrase in (
            "above product",
            "above products",
            "above result",
            "above results",
            "above conversation",
            "previous product",
            "previous products",
            "previous result",
            "previous results",
            "earlier product",
            "earlier products",
            "earlier result",
            "earlier results",
            "these products",
            "these results",
            "those products",
            "those results",
            "among these",
            "among those",
            "just discussed",
            "from the products we discussed",
            "from our conversation",
            "from the conversation",
            "in the conversation",
        )
    )


def product_dict(product: Product) -> dict[str, Any]:
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price": product.price,
        "category": product.category,
        "stock": product.stock,
        "image_url": product.image_url,
        "brand": product.brand,
        "model": product.model,
        "specifications": product.specifications or {},
        "features": product.features or [],
        "highlights": product.highlights or [],
        "compatibility": product.compatibility or [],
        "warranty": product.warranty,
        "advantages": product.advantages or [],
        "limitations": product.limitations or [],
        "metadata": product.metadata_json or {},
        "availability": product.availability,
        "low_stock_threshold": product.low_stock_threshold,
    }


def product_search_text(product: Product | dict[str, Any]) -> str:
    """Build a searchable view from every customer-facing catalog field."""
    if isinstance(product, Product):
        values = [
            product.name,
            product.description,
            product.category,
            product.brand or "",
            product.model or "",
            product.specifications or {},
            product.features or [],
            product.highlights or [],
            product.compatibility or [],
            product.advantages or [],
            product.limitations or [],
            product.warranty or "",
        ]
    else:
        values = [
            product.get(key, "")
            for key in (
                "name", "description", "category", "brand", "model",
                "specifications", "features", "highlights", "compatibility",
                "advantages", "limitations", "warranty",
            )
        ]
    return " ".join(json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value) for value in values).lower()


def search_products(
    db: Session,
    query: str = "",
    category: str | None = None,
    max_price: float | None = None,
    min_stock: int | None = None,
    sort_by: str = "relevance",
    limit: int = 6,
) -> list[dict[str, Any]]:

    stmt = select(Product)

    if category:
        stmt = stmt.where(Product.category.ilike(category.strip()))

    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)

    if min_stock is not None:
        stmt = stmt.where(Product.stock >= min_stock)

    products = list(db.scalars(stmt).all())

    words = [
        word
        for word in (query or "").lower().replace(",", " ").split()
        if len(word) > 2
    ]
    normalized_query = (query or "").lower().strip()

    def score(product: Product) -> int:
        searchable_text = product_search_text(product)

        token_score = sum(
            1 for word in words if word in searchable_text
        )
        exact_name_bonus = 100 if normalized_query and product.name.lower() in normalized_query else 0
        return exact_name_bonus + token_score

    if words:
        products = [
            product
            for product in products
            if score(product) > 0
        ]

    if sort_by == "price_asc":
        products.sort(key=lambda product: product.price)

    elif sort_by == "price_desc":
        products.sort(
            key=lambda product: product.price,
            reverse=True,
        )

    elif sort_by == "stock_desc":
        products.sort(
            key=lambda product: product.stock,
            reverse=True,
        )

    else:
        products.sort(
            key=lambda product: (-score(product), product.price)
        )

    safe_limit = max(1, min(int(limit or 6), 6))

    return [
        product_dict(product)
        for product in products[:safe_limit]
    ]


def execute_tool(
    db: Session,
    name: str,
    arguments: dict[str, Any],
    user_message: str = "",
) -> dict[str, Any]:

    if name == "search_products":
        search_arguments = dict(arguments)

        categories = {CATEGORY_ALIASES[m.group().lower()] for m in category_matches(user_message)}
        category_hint = detect_category(user_message)
        if len(categories) > 1:
            requested = detect_category(str(arguments.get("category") or arguments.get("query", "")))
            if requested in categories:
                category_hint = requested

        if category_hint:
            search_arguments["category"] = category_hint
            search_arguments["query"] = ""

        allowed_keys = {
            "query",
            "category",
            "max_price",
            "min_stock",
            "sort_by",
            "limit",
        }

        search_arguments = {
            key: value
            for key, value in search_arguments.items()
            if key in allowed_keys
        }

        return {
            "products": search_products(
                db,
                **search_arguments,
            )
        }

    if name == "get_product":
        product_id = arguments.get("product_id")

        product = (
            db.get(Product, int(product_id))
            if product_id is not None
            else None
        )

        if not product and arguments.get("product_name"):
            return {
                "products": search_products(
                    db,
                    query=str(arguments["product_name"]),
                    limit=1,
                )
            }

        return {
            "products": (
                [product_dict(product)]
                if product
                else []
            ),
            "message": (
                "Product not found"
                if not product
                else ""
            ),
        }

    if name == "compare_products":
        ids = arguments.get("product_ids", [])

        if not isinstance(ids, list):
            ids = []

        safe_ids = [
            int(value)
            for value in ids[:10]
            if str(value).isdigit()
        ]

        if not safe_ids:
            return {"products": []}

        products = db.scalars(
            select(Product).where(Product.id.in_(safe_ids))
        ).all()

        product_map = {
            product.id: product
            for product in products
        }

        return {
            "products": [
                product_dict(product_map[product_id])
                for product_id in safe_ids
                if product_id in product_map
            ]
        }

    return {"error": f"Unknown tool: {name}"}


def collect_product_ids(
    value: Any,
    output: list[int],
) -> None:

    if isinstance(value, dict):

        if (
            isinstance(value.get("id"), int)
            and "name" in value
        ):
            output.append(value["id"])

        for child in value.values():
            collect_product_ids(child, output)

    elif isinstance(value, list):

        for child in value:
            collect_product_ids(child, output)


def ask_gemini(
    message: str,
) -> tuple[str, list[int]]:

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(
            timeout=GEMINI_TIMEOUT_SECONDS * 1000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )

    instructions = (
        "You are ElectroChat AI, a helpful electronics store assistant. "
        "Answer using only results returned by catalog tools. "
        "Always call a tool for product questions. "
        "Search separately for each requested category. Catalog categories include "
        + ", ".join(sorted(set(CATEGORY_ALIASES.values()))) + ". "
        "Never invent product facts. "
        "Keep the answer concise; the application renders products as cards. "
        "For decreasing price or budget order, use price_desc. "
        "For increasing price or budget order, use price_asc. "
        "Do not expose database or API-key configuration details."
    )

    started = time.perf_counter()

    try:
        interaction = client.interactions.create(
            model=settings.gemini_model,
            input=(
                f"{instructions}\n\n"
                f"User question:\n{message}"
            ),
            tools=TOOLS,
            timeout=GEMINI_TIMEOUT_SECONDS,
        )

        ids: list[int] = []

        for round_number in range(MAX_INTERACTION_ROUNDS):

            calls = [
                step
                for step in interaction.steps
                if step.type == "function_call"
            ]

            if not calls:
                answer = (
                    interaction.output_text
                    or "I could not generate an answer."
                )

                if (
                    len(answer) > 500
                    or answer.count("\n") > 5
                ):
                    answer = (
                        f"I found {len(dict.fromkeys(ids))} matching "
                        "products. They are shown below as structured cards."
                    )

                logger.info(
                    "Gemini chat completed in %.2f seconds",
                    time.perf_counter() - started,
                )

                return answer.strip(), list(dict.fromkeys(ids))

            function_results = []

            for call in calls:

                arguments = (
                    call.arguments
                    if isinstance(call.arguments, dict)
                    else json.loads(call.arguments or "{}")
                )

                # Open a short-lived database session for the tool.
                # It closes before the next external Gemini request.
                with SessionLocal() as tool_db:
                    result = execute_tool(
                        tool_db,
                        call.name,
                        arguments,
                        message,
                    )

                collect_product_ids(result, ids)

                function_results.append({
                    "type": "function_result",
                    "name": call.name,
                    "call_id": call.id,
                    "result": [
                        {
                            "type": "text",
                            "text": json.dumps(result),
                        }
                    ],
                })

            interaction = client.interactions.create(
                model=settings.gemini_model,
                previous_interaction_id=interaction.id,
                tools=TOOLS,
                input=function_results,
                timeout=GEMINI_TIMEOUT_SECONDS,
            )

        logger.warning(
            "Gemini exceeded the permitted tool rounds"
        )

        raise TimeoutError(
            "The assistant exceeded its permitted processing rounds."
        )

    finally:
        logger.info(
            "Gemini request finished after %.2f seconds",
            time.perf_counter() - started,
        )


def answer_with_fallback(
    db: Session,
    message: str,
) -> tuple[str, list[int]]:

    independent_requests = split_multi_intent_request(message)
    if len(independent_requests) > 1:
        sections: list[str] = []
        product_ids: list[int] = []
        for request in independent_requests:
            section_answer, section_ids = answer_with_fallback(db, request)
            sections.append(section_answer)
            product_ids.extend(section_ids)
        return "\n\n".join(sections), list(dict.fromkeys(product_ids))

    category = detect_category(message)
    sort_by = detect_sort_order(message)

    normalized = message.lower()

    budget_match = re.search(
        r"(?:under|below|less than|up to|upto|budget of|within)"
        r"\s*(?:₹|rs\.?\s*)?([\d,]+(?:\.\d+)?)\s*(k)?",
        normalized,
    )

    max_price = None

    if budget_match:
        max_price = float(
            budget_match.group(1).replace(",", "")
        )

        if budget_match.group(2):
            max_price *= 1000

    requires_stock = any(
        term in normalized
        for term in (
            "in stock",
            "available",
            "availability",
        )
    )

    recommendation_intent = any(
        term in normalized
        for term in (
            "recommend",
            "suggest",
            "best",
            "best for",
            "suitable for",
            "good for",
            "which .* should",
        )
    )

    named_product_request = any(
        product.name.lower() in normalized
        for product in db.scalars(select(Product)).all()
    )

    detail_request = not recommendation_intent and (
        any(
            term in normalized
            for term in (
                "features",
                "specifications",
                "specs",
                "processor",
                "battery",
                "advantages",
                "limitations",
                "pros and cons",
                "tell me about",
                "details of",
            )
        )
        or (
            named_product_request
            and any(term in normalized for term in ("available", "availability", "in stock", "camera"))
        )
    )

    if (
        category == "Phones"
        and "battery" in normalized
        and any(term in normalized for term in ("largest", "highest", "biggest", "most"))
    ):
        battery_candidates = search_products(db, category="Phones", limit=50)

        def battery_capacity(product: dict[str, Any]) -> int:
            searchable = " ".join(
                [product["name"], product["description"]]
                + [str(value) for value in product.get("specifications", {}).values()]
            )
            matches = re.findall(r"(\d[\d,]*)\s*mAh\b", searchable, flags=re.IGNORECASE)
            return max((int(value.replace(",", "")) for value in matches), default=-1)

        specified_batteries = [
            product for product in battery_candidates if battery_capacity(product) >= 0
        ]
        if specified_batteries:
            product = min(
                specified_batteries,
                key=lambda item: (-battery_capacity(item), item["price"]),
            )
            return (
                f"Among phone listings with a numeric battery capacity, {product['name']} "
                f"has the largest stated capacity at {battery_capacity(product):,}mAh and costs "
                f"₹{product['price']:,.0f}. Other phone listings do not all include comparable "
                "battery-capacity data, so the catalog cannot verify a store-wide maximum.",
                [product["id"]],
            )

    if detail_request:
        candidates = search_products(db, query=message, limit=1)
        if candidates:
            product = candidates[0]
            specification_lines = [
                f"{key.replace('_', ' ').title()}: {value}"
                for key, value in product.get("specifications", {}).items()
            ]
            feature_lines = product.get("features", []) or []
            advantages = product.get("advantages", []) or []
            limitations = product.get("limitations", []) or []
            answer_parts = [
                f"{product['name']} is listed at ₹{product['price']:,.0f} "
                f"with {product['stock']} units in stock.",
                product["description"],
            ]
            if specification_lines:
                answer_parts.append("Specifications: " + "; ".join(specification_lines) + ".")
            if feature_lines:
                answer_parts.append("Features: " + ", ".join(feature_lines) + ".")
            if advantages:
                answer_parts.append("Advantages: " + ", ".join(advantages) + ".")
            if limitations:
                answer_parts.append("Limitations: " + ", ".join(limitations) + ".")
            if not specification_lines and not feature_lines:
                answer_parts.append(
                    "The catalog does not contain more structured specifications "
                    "for this product yet; I have not inferred any missing facts."
                )
            return " ".join(answer_parts), [product["id"]]

    # Resolve structured catalog attributes before the generic text search.
    # The demo catalog stores capacity in product descriptions, so this is a
    # grounded extraction rather than an LLM guess.
    if (
        category == "Accessories"
        and "power bank" in normalized
        and "capacity" in normalized
    ):
        capacity_candidates = search_products(
            db,
            query="power bank",
            category="Accessories",
            min_stock=1 if requires_stock else None,
            limit=50,
        )

        def capacity_value(product: dict[str, Any]) -> int:
            text = f"{product['name']} {product['description']}"
            match = re.search(r"(\d[\d,]*)\s*mAh", text, flags=re.IGNORECASE)
            return int(match.group(1).replace(",", "")) if match else -1

        capacity_candidates.sort(
            key=lambda product: (-capacity_value(product), product["price"])
        )
        if capacity_candidates:
            product = capacity_candidates[0]
            return (
                f"The highest-capacity power bank is {product['name']} at "
                f"₹{product['price']:,.0f}, with {product['stock']} units in stock. "
                f"It provides {capacity_value(product):,}mAh capacity.",
                [product["id"]],
            )

    if category and re.search(r"\bmid[ -]?range\b", normalized):
        mid_range_candidates = search_products(
            db,
            category=category,
            min_stock=1 if requires_stock else None,
            limit=50,
        )
        if mid_range_candidates:
            ordered = sorted(mid_range_candidates, key=lambda product: product["price"])
            median_price = ordered[(len(ordered) - 1) // 2]["price"]
            product = min(
                ordered,
                key=lambda item: (abs(item["price"] - median_price), item["price"]),
            )
            category_label = {
                "Smartwatches": "smartwatch",
                "Headphones": "headphones",
                "Earbuds": "earbuds",
                "Accessories": "accessory",
            }.get(category, category.lower().rstrip("s"))
            return (
                f"A mid-range {category_label} option is "
                f"{product['name']} at ₹{product['price']:,.0f}, with "
                f"{product['stock']} units in stock.",
                [product["id"]],
            )

    recommendation_request = recommendation_intent

    if recommendation_request:
        inferred_category = category
        if not inferred_category:
            if any(term in normalized for term in ("programming", "coding", "developer", "machine learning", "data science")):
                inferred_category = "Laptops"
            elif any(term in normalized for term in ("photography", "camera", "photos")):
                inferred_category = "Phones"
            elif any(term in normalized for term in ("travelling", "travel", "office calls", "noise")):
                inferred_category = "Headphones"
            elif any(term in normalized for term in ("gps", "fitness", "workout")):
                inferred_category = "Smartwatches"

        power_bank_request = category == "Accessories" and bool(
            re.search(r"\bpower\s*banks?\b", normalized)
        )
        low_range_request = any(
            phrase in normalized
            for phrase in ("low range", "lower price", "lowest price", "cheapest", "budget", "affordable")
        )
        recommendation_pool = search_products(
            db,
            query="power bank" if power_bank_request else "",
            category=inferred_category,
            max_price=max_price,
            min_stock=1 if requires_stock else None,
            limit=6,
        )
        if power_bank_request:
            recommendation_pool = [
                product for product in recommendation_pool
                if re.search(
                    r"\bpower\s*bank\b",
                    product_search_text(product),
                    re.IGNORECASE,
                )
            ]

        def recommendation_score(product: dict[str, Any]) -> tuple[int, list[str]]:
            searchable = product_search_text(product)
            score = 0
            reasons: list[str] = []
            if inferred_category and product["category"] == inferred_category:
                score += 5
                reasons.append(f"matches the {inferred_category.lower()} category")
            if max_price is not None and product["price"] <= max_price:
                score += 3
                reasons.append("fits the stated budget")
            for term, points, label in (
                ("programming", 3, "coding-oriented description"),
                ("coding", 3, "coding-oriented description"),
                ("machine learning", 3, "suitable memory/performance wording"),
                ("data science", 3, "suitable memory/performance wording"),
                ("photography", 3, "camera-focused description"),
                ("travel", 2, "portable or travel-friendly wording"),
                ("office", 2, "office-use wording"),
                ("battery", 2, "battery-focused description"),
                ("gps", 3, "GPS capability wording"),
            ):
                if term in normalized and term in searchable:
                    score += points
                    reasons.append(label)
            intent_synonyms = {
                "hearing": ("sound", "audio", "stereo", "balanced", "acoustic"),
                "audio": ("sound", "stereo", "balanced", "acoustic"),
                "sound": ("audio", "stereo", "balanced", "acoustic"),
                "quality": ("oled", "qled", "4k", "hdr", "stereo", "balanced"),
                "connect": ("bluetooth", "wifi", "wi-fi", "usb-c"),
                "compatible": ("compatibility", "android", "ios", "bluetooth"),
            }
            matched_intent = []
            for intent, synonyms in intent_synonyms.items():
                if intent in normalized and any(term in searchable for term in synonyms):
                    matched_intent.append(intent)
            if matched_intent:
                score += min(3, len(matched_intent) * 2)
                reasons.append("matches listed product features")
            if product["stock"] > 0:
                score += 1
                reasons.append("currently available")
            return score, list(dict.fromkeys(reasons))

        ranked = sorted(
            ((recommendation_score(product), product) for product in recommendation_pool),
            key=lambda item: (
                -item[0][0],
                item[1]["price"] if low_range_request else -item[1]["price"],
            ),
        )[:1 if low_range_request else 3]
        if ranked:
            lines = [
                f"{index}. {product['name']} — ₹{product['price']:,.0f}. "
                f"Why: {', '.join(reasons[:3])}."
                for index, ((_, reasons), product) in enumerate(ranked, 1)
            ]
            caveats = []
            if any(term in normalized for term in ("quality", "hearing", "sound", "audio")):
                caveats.append(
                    "The catalog has no standardized sound or overall quality ratings, "
                    "so these are grounded in listed features rather than a verified quality score."
                )
            if any(term in normalized for term in ("compatible", "connect", "works with")):
                has_compatibility_data = any(product.get("compatibility") for _, product in ranked)
                if not has_compatibility_data:
                    caveats.append(
                        "The catalog does not specify device compatibility for these listings; "
                        "I cannot verify that a watch connects to every phone."
                    )
            return (
                "I ranked these live catalog options using the available product details. "
                + " ".join(lines)
                + (" " + " ".join(caveats) if caveats else ""),
                [product["id"] for (_, product) in ranked],
            )

    products = search_products(
        db,
        query="" if category else message,
        category=category,
        max_price=max_price,
        min_stock=1 if requires_stock else None,
        sort_by=sort_by,
        limit=6,
    )

    all_categories_request = category is None and any(
        phrase in normalized
        for phrase in (
            "all categories",
            "every category",
            "each category",
            "from all category",
            "from every category",
        )
    )
    if all_categories_request:
        category_rows = db.scalars(select(Product.category).distinct()).all()
        products = []
        for product_category in category_rows:
            category_result = search_products(
                db,
                category=product_category,
                max_price=max_price,
                min_stock=1 if requires_stock else None,
                sort_by=sort_by,
                limit=1,
            )
            products.extend(category_result)
        products.sort(key=lambda product: product["price"], reverse=sort_by == "price_desc")

    if not products:

        scope = category.lower() if category else "products"

        answer = (
            f"I could not find {scope} matching that request "
            "in the current catalog. Try another category, "
            "price range, or feature."
        )

    else:

        scope = category.lower() if category else (
            "one product from each category"
            if all_categories_request
            else "matching products"
        )

        details = []

        if max_price is not None:
            details.append(f"within ₹{max_price:,.0f}")

        if sort_by == "price_desc":
            details.append("highest price first")

        elif sort_by == "price_asc":
            details.append("lowest price first")

        if requires_stock:
            details.append("currently in stock")

        qualifier = (
            f" ({', '.join(details)})"
            if details
            else ""
        )

        answer = (
            f"Here are {scope} from the live catalog"
            f"{qualifier}. "
            "The product cards below contain the exact "
            "price, stock, and features."
        )

    return answer, [
        product["id"]
        for product in products
    ]


def answer_chat(
    db: Session,
    message: str,
    context_message: str | None = None,
) -> tuple[str, list[int]]:

    # Catalog multi-intent requests must be fulfilled clause by clause even
    # when Gemini is configured. The model may otherwise choose only one of
    # several valid search calls and silently omit the remaining categories.
    if len(split_multi_intent_request(message)) > 1:
        return answer_with_fallback(db, message)

    knowledge_hits = retrieve_documents(db, message, top_k=2)
    if knowledge_hits and any(term in message.lower() for term in ("manual", "guide", "warranty", "setup", "policy", "document", "troubleshoot")):
        excerpts = " ".join(hit["text"] for hit in knowledge_hits)
        sources = "; ".join(f"{hit['title']} (chunk {hit['chunk_index'] + 1})" for hit in knowledge_hits)
        return (
            "Based on the retrieved store documents: "
            f"{excerpts} Sources: {sources}. "
            "I used only indexed document text and did not infer missing instructions.",
            [hit["product_id"] for hit in knowledge_hits if hit["product_id"]],
        )

    if not settings.gemini_api_key:
        return answer_with_fallback(db, message)

    try:
        return ask_gemini(context_message or message)

    except Exception:
        logger.exception(
            "Gemini request failed. Using catalog fallback."
        )

        return answer_with_fallback(db, message)
