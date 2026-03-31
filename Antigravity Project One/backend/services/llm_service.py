import json
import logging
import random
from typing import List, Optional

from config.settings import settings

logger = logging.getLogger("firstfintech")

# The structured prompt template used to instruct the LLM
SYSTEM_PROMPT = """You are a senior QA engineer. Generate structured test cases from the provided context.
Return ONLY a valid JSON array. Each item must have these exact keys:
- id: string (e.g. "TC-001")
- title: string
- preconditions: string
- steps: string (numbered steps separated by newlines)
- expectedResult: string
- priority: string ("High", "Medium", or "Low")

Do not include any markdown, explanation, or wrapping. Output raw JSON only."""


def build_user_prompt(
    context_text: str,
    module_type: str = "UAT",
    epic_id: Optional[str] = None,
    story_id: Optional[str] = None,
    base_test_id: Optional[str] = None,
) -> str:
    """Build the user-facing prompt to send to the LLM."""
    parts = [f"Generate {module_type} test cases for the following context:\n\n{context_text}"]
    if epic_id:
        parts.append(f"\nEpic ID: {epic_id}")
    if story_id:
        parts.append(f"\nStory ID: {story_id}")
    if base_test_id:
        parts.append(f"\nUse base test case ID prefix: {base_test_id}")
    parts.append("\nGenerate at least 5 comprehensive test cases covering positive, negative, and boundary scenarios.")
    return "\n".join(parts)


async def generate_test_cases(
    context_text: str,
    module_type: str = "UAT",
    epic_id: Optional[str] = None,
    story_id: Optional[str] = None,
    base_test_id: Optional[str] = None,
    api_key: Optional[str] = None,
) -> List[dict]:
    """
    Generate test cases by calling the OpenAI API.
    Falls back to mock generation if no API key is configured.
    """
    # Key selection logic:
    # 1. Prefer database key if it exists and is NOT a masked placeholder
    # 2. Fallback to environment variable key
    db_key = api_key if (api_key and "•" not in api_key and api_key.strip() != "") else None
    
    if db_key:
        logger.info(f"Using LLM API key from database (starts with {db_key[:6]})")
        final_key = db_key
    else:
        logger.info("Using LLM API key from environment (.env)")
        final_key = settings.OPENAI_API_KEY

    # If NO key is found or it's a placeholder, trigger SMART FALLBACK
    if not final_key or final_key.startswith("sk-your") or final_key.strip() == "":
        logger.info("No valid API key configured. Triggering Smart Fallback Engine.")
        return _generate_smart_fallback(context_text, module_type, base_test_id)

    try:
        # Detect provider based on key prefix
        if final_key.startswith("AIza"):
            logger.info("Detected Google AI Studio key, using Gemini LLM model (gemini-2.0-flash).")
            return await _call_gemini(context_text, module_type, epic_id, story_id, base_test_id, final_key)
        elif final_key.startswith("gsk_"):
            logger.info("Detected Groq key, using Groq model (llama-3.1-70b-versatile).")
            return await _call_groq(context_text, module_type, epic_id, story_id, base_test_id, final_key)
        else:
            logger.info("Detected OpenAI key, using OpenAI GPT model (gpt-4o-mini).")
            return await _call_openai(context_text, module_type, epic_id, story_id, base_test_id, final_key)
    except Exception as e:
        logger.error(f"LLM API call failed with error: {str(e)}. Triggering Smart Fallback Engine as safety measure.")
        # Instead of raising error, we provide high-quality fallback per user instructions
        return _generate_smart_fallback(context_text, module_type, base_test_id)

async def _call_gemini(
    context_text: str,
    module_type: str,
    epic_id: Optional[str],
    story_id: Optional[str],
    base_test_id: Optional[str],
    api_key: str,
) -> List[dict]:
    """Make the actual Google Generative AI (Gemini) API call."""
    import google.generativeai as genai

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.0-flash")

    user_prompt = build_user_prompt(context_text, module_type, epic_id, story_id, base_test_id)
    full_prompt = f"{SYSTEM_PROMPT}\n\nTask:\n{user_prompt}"

    response = model.generate_content(full_prompt)
    content = response.text.strip()

    # Strip potential markdown fences
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(lines[1:])  # remove opening fence
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        # Handle cases where the text has 'json' at the start of the code format
        if content.startswith("json\n"):
            content = content[5:]

    test_cases = json.loads(content)
    if not isinstance(test_cases, list):
        raise ValueError("LLM response is not a JSON array")

    return test_cases


async def _call_openai(
    context_text: str,
    module_type: str,
    epic_id: Optional[str],
    story_id: Optional[str],
    base_test_id: Optional[str],
    api_key: str,
) -> List[dict]:
    """Make the actual OpenAI API call."""
    from openai import OpenAI
    import httpx

    # Explicitly creating an httpx client without passing proxy environment variables
    # to avoid the "unexpected keyword argument 'proxies'" error seen on some Windows systems.
    http_client = httpx.Client(trust_env=False)
    client = OpenAI(api_key=api_key, http_client=http_client)

    user_prompt = build_user_prompt(context_text, module_type, epic_id, story_id, base_test_id)

    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        max_tokens=2000,
    )

    content = response.choices[0].message.content.strip()

    # Strip potential markdown fences
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(lines[1:])  # remove opening fence
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

    test_cases = json.loads(content)
    if not isinstance(test_cases, list):
        raise ValueError("LLM response is not a JSON array")

    return test_cases


async def _call_groq(
    context_text: str,
    module_type: str,
    epic_id: Optional[str],
    story_id: Optional[str],
    base_test_id: Optional[str],
    api_key: str,
) -> List[dict]:
    """Make the actual Groq API call."""
    from groq import Groq
    import httpx

    # Using trust_env=False to avoid proxy issues similar to the OpenAI client
    http_client = httpx.Client(trust_env=False)
    client = Groq(api_key=api_key, http_client=http_client)

    user_prompt = build_user_prompt(context_text, module_type, epic_id, story_id, base_test_id)

    response = client.chat.completions.create(
        model="llama-3.1-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        max_tokens=2000,
    )

    content = response.choices[0].message.content.strip()

    # Strip potential markdown fences
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(lines[1:])  # remove opening fence
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        if content.startswith("json\n"):
            content = content[5:]

    test_cases = json.loads(content)
    if not isinstance(test_cases, list):
        raise ValueError("LLM response is not a JSON array")

    return test_cases


def _generate_smart_fallback(context_text: str, module_type: str, base_id: Optional[str] = None) -> List[dict]:
    """
    Robust rule-based generator that identifies feature types (Auth, Fintech, KYC, etc.)
    and produces high-quality, structured test cases as a fallback for AI.
    """
    text = context_text.lower()
    prefix = base_id if base_id else f"TC-{module_type}"
    
    # Feature Category Detection
    category = "GENERIC"
    if any(k in text for k in ["login", "auth", "otp", "password", "sign", "credential"]):
        category = "AUTH"
    elif any(k in text for k in ["wallet", "balance", "payment", "transfer", "transaction", "checkout", "money", "fund"]):
        category = "FINTECH"
    elif any(k in text for k in ["kyc", "profile", "account", "settings", "identity", "onboarding"]):
        category = "USER"

    # Template Scenarios
    templates = {
        "AUTH": [
            {"title": "Verify successful login with valid encrypted credentials", "type": "POSITIVE", "priority": "High", "pre": "User account exists and account is not locked."},
            {"title": "Verify system block after multiple failed authentication attempts", "type": "NEGATIVE", "priority": "High", "pre": "User is on the login page."},
            {"title": "Verify validation for empty or null mandatory credential fields", "type": "VALIDATION", "priority": "Medium", "pre": "Login form is displayed."},
            {"title": "Verify session termination and cleanup after successful logout", "type": "EDGE", "priority": "Medium", "pre": "User is currently authenticated."},
            {"title": "Verify encryption of sensitive credentials in transit (HTTPS/TLS)", "type": "SECURITY", "priority": "High", "pre": "Network interception tools are active."}
        ],
        "FINTECH": [
            {"title": "Verify successful transaction processing with sufficient balance", "type": "POSITIVE", "priority": "High", "pre": "User has verified wallet and sufficient funds."},
            {"title": "Verify transaction rejection for insufficient account funds", "type": "NEGATIVE", "priority": "High", "pre": "User attempts to transfer more than available balance."},
            {"title": "Verify duplicate transaction prevention (Idempotency check)", "type": "SECURITY", "priority": "High", "pre": "Single transaction request is sent twice rapidly."},
            {"title": "Verify boundary validation for minimum/maximum transaction amounts", "type": "EDGE", "priority": "Medium", "pre": "User enters amounts at the exact limit."},
            {"title": "Verify data integrity and ledger consistency after successful payment", "type": "VALIDATION", "priority": "High", "pre": "Database state is monitored."}
        ],
        "USER": [
            {"title": "Verify successful profile update with valid onboarding data", "type": "POSITIVE", "priority": "Medium", "pre": "User is logged in to the account dashboard."},
            {"title": "Verify rejection of KYC documents with invalid formats or size", "type": "NEGATIVE", "priority": "High", "pre": "User is on the document upload screen."},
            {"title": "Verify real-time validation of email format and phone uniqueness", "type": "VALIDATION", "priority": "Medium", "pre": "Registration form is active."},
            {"title": "Verify handling of special characters in name and address fields", "type": "EDGE", "priority": "Low", "pre": "Onboarding form is displayed."},
            {"title": "Verify PII data masking in system logs and user profile view", "type": "SECURITY", "priority": "High", "pre": "Administrative log access is available."}
        ],
        "GENERIC": [
            {"title": "Verify primary feature flow completes successfully with valid data", "type": "POSITIVE", "priority": "High", "pre": "Environment is stable and data is prepared."},
            {"title": "Verify system error handling when processing invalid input data", "type": "NEGATIVE", "priority": "Medium", "pre": "Form/API is exposed to invalid data types."},
            {"title": "Verify field-level validation and presence of mandatory attributes", "type": "VALIDATION", "priority": "Medium", "pre": "Data entry screen is active."},
            {"title": "Verify system behavior under extreme input length or boundary values", "type": "EDGE", "priority": "Low", "pre": "System is at full load."},
            {"title": "Verify access control and authorization of non-public resources", "type": "SECURITY", "priority": "High", "pre": "User is authenticated with low-level permissions."}
        ]
    }

    # Generate Case List (Satisfying: 2 Pos, 2 Neg, 1 Val, 1 Edge, 1 Sec)
    selected = templates[category]
    raw_list = [
        selected[0], # Pos 1
        {"title": f"Verify system successfully processes {category} request and returns output", "type": "POSITIVE", "priority": "High", "pre": "System is operational."}, # Pos 2
        selected[1], # Neg 1
        {"title": f"Verify system gracefully handles backend timeout for {category} operations", "type": "NEGATIVE", "priority": "Medium", "pre": "Simulated network latency."}, # Neg 2
        selected[2], # Val
        selected[3], # Edge
        selected[4]  # Security
    ]

    result = []
    for i, item in enumerate(raw_list, 1):
        # Build dynamic steps based on category
        steps = ""
        if category == "AUTH":
            steps = "1. Navigate to the login portal.\n2. Enter credentials and click sign in.\n3. Verify response from authentication service."
        elif category == "FINTECH":
            steps = "1. Authenticate and navigate to transaction module.\n2. Enter recipient and amount.\n3. Execute transaction and check ledger updates."
        else:
            steps = "1. Access the specific module/feature.\n2. Perform required input operations.\n3. Submit and verify system response."

        result.append({
            "id": f"{prefix}-{str(i).zfill(3)}",
            "title": item["title"],
            "preconditions": item["pre"],
            "steps": steps,
            "expectedResult": f"System processes the {item['type']} scenario correctly with expected status and logs.",
            "priority": item["priority"]
        })

    return result

