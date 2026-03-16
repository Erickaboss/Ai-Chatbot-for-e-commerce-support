"""Intent classifier — keyword scoring with priority ordering."""
import re

# Each intent has (patterns, priority) — higher priority wins ties
INTENTS = {
    "greeting": (
        [r"^hi\b", r"^hello\b", r"^hey\b", r"^good\s+(morning|afternoon|evening|day)",
         r"^howdy", r"^greetings", r"^sup\b", r"^yo\b"],
        10
    ),
    "farewell": (
        [r"\bbye\b", r"\bgoodbye\b", r"see you", r"that'?s all", r"no more questions",
         r"thanks.*bye", r"thank you.*bye"],
        10
    ),
    "help": (
        [r"\bhelp\b", r"what can you do", r"how does this work", r"what do you (do|offer)",
         r"your (capabilities|features)", r"how (can|do) (i|you)"],
        8
    ),
    "track_order": (
        [r"ORD-\d+", r"track\b", r"where is my (order|package|parcel)",
         r"order\s+status", r"shipment\s+status", r"delivery\s+status",
         r"when will.*arrive", r"has.*shipped", r"dispatch(ed)?",
         r"out for delivery", r"in transit"],
        9
    ),
    "order_lookup": (
        [r"my orders?\b", r"order (details|history|info)", r"past orders?",
         r"previous orders?", r"show.*orders?", r"list.*orders?",
         r"what (did|have) i (order|buy|purchase)"],
        8
    ),
    "return_refund": (
        [r"\breturn\b", r"\brefund\b", r"\bexchange\b", r"cancel.*order",
         r"wrong item", r"damaged", r"defective", r"not as described",
         r"money back", r"send.*back", r"replace"],
        9
    ),
    "price_check": (
        [r"how much (is|does|cost)", r"what.*price", r"price of",
         r"cost of", r"how expensive", r"cheapest", r"most affordable"],
        7
    ),
    "size_help": (
        [r"size guide", r"what size", r"size chart", r"which size",
         r"fit.*size", r"size.*fit", r"measurements?"],
        7
    ),
    "product_search": (
        [r"\brecommend\b", r"\bsuggest\b", r"looking for", r"find\b",
         r"show me", r"do you have", r"search\b", r"browse\b",
         r"\bdress(es)?\b", r"\bshirt(s)?\b", r"\bpants\b", r"\btrousers\b",
         r"\bshoes?\b", r"\bjacket(s)?\b", r"\btop(s)?\b", r"\bskirt(s)?\b",
         r"\bkurta(s)?\b", r"\bsaree?\b", r"\bleggings?\b", r"\bjeans?\b",
         r"\bsweater(s)?\b", r"\bhoodie(s)?\b", r"\bcoat(s)?\b", r"\bblouse(s)?\b",
         r"\bwomen('?s)?\b", r"\bmen('?s)?\b", r"\bkids?\b", r"\bgirls?\b", r"\bboys?\b",
         r"\bclothing\b", r"\bfashion\b", r"\boutfit(s)?\b", r"\bwear\b",
         r"\bbuy\b", r"\bpurchase\b", r"\bshop\b",
         r"\bdiscount(s)?\b", r"\bsale\b", r"\bcheap\b", r"\baffordable\b",
         r"best seller", r"popular", r"trending", r"new arrival",
         r"under \d+", r"below \d+", r"budget"],
        6
    ),
}

def classify_intent(text: str) -> str:
    text_lower = text.lower().strip()
    best_intent = "general"
    best_score = 0
    best_priority = 0

    for intent, (patterns, priority) in INTENTS.items():
        score = sum(1 for p in patterns if re.search(p, text_lower, re.IGNORECASE))
        if score > best_score or (score == best_score and priority > best_priority and score > 0):
            best_score = score
            best_intent = intent
            best_priority = priority

    return best_intent if best_score > 0 else "general"

def extract_price_filter(text: str) -> tuple[float | None, float | None]:
    """Extract min/max price from text like 'under 1000' or 'between 500 and 2000'."""
    text_lower = text.lower()
    max_price = None
    min_price = None

    m = re.search(r"under\s+(\d+)", text_lower)
    if m:
        max_price = float(m.group(1))

    m = re.search(r"below\s+(\d+)", text_lower)
    if m:
        max_price = float(m.group(1))

    m = re.search(r"less than\s+(\d+)", text_lower)
    if m:
        max_price = float(m.group(1))

    m = re.search(r"above\s+(\d+)", text_lower)
    if m:
        min_price = float(m.group(1))

    m = re.search(r"between\s+(\d+)\s+and\s+(\d+)", text_lower)
    if m:
        min_price = float(m.group(1))
        max_price = float(m.group(2))

    m = re.search(r"budget.*?(\d+)", text_lower)
    if m and not max_price:
        max_price = float(m.group(1))

    return min_price, max_price

def extract_gender(text: str) -> str | None:
    text_lower = text.lower()
    if re.search(r"\bwomen('?s)?\b|\bfemale\b|\bladies\b|\bgirls?\b", text_lower):
        return "Women"
    if re.search(r"\bmen('?s)?\b|\bmale\b|\bgents?\b|\bboys?\b", text_lower):
        return "Men"
    return None

def extract_discount_filter(text: str) -> float | None:
    """Extract minimum discount % from text like 'at least 30% off'."""
    text_lower = text.lower()
    m = re.search(r"(\d+)\s*%\s*(off|discount)", text_lower)
    if m:
        return float(m.group(1))
    if re.search(r"\bbig\s+discount\b|\bheavy\s+discount\b|\bmax\s+discount\b", text_lower):
        return 30.0
    return None
