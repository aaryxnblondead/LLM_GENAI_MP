import datetime as dt
import html
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

try:
    import google.generativeai as genai
except Exception:
    genai = None


st.set_page_config(page_title="✈️ AI Travel Planner", page_icon="✈️", layout="wide")
load_dotenv()

INTEREST_OPTIONS: Tuple[str, ...] = (
    "Beach",
    "Adventure",
    "Culture",
    "Food",
    "Shopping",
    "Nature",
    "Nightlife",
    "History",
    "Wellness",
)

SYSTEM_PROMPT = (
    "You are an expert AI Travel Planning Agent. You create practical, realistic, "
    "and personalized itineraries with costs in INR. Return only valid JSON."
)


def initialize_session_state() -> None:
    """Initialize all session state variables used by the app."""
    if "generated_plan" not in st.session_state:
        st.session_state.generated_plan = None
    if "last_inputs" not in st.session_state:
        st.session_state.last_inputs = None
    if "is_demo_mode" not in st.session_state:
        st.session_state.is_demo_mode = False
    if "plan_markdown" not in st.session_state:
        st.session_state.plan_markdown = ""


def inject_custom_css() -> None:
    """Inject custom CSS for the app's visual style and layout polish."""
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=Manrope:wght@400;500;700;800&display=swap');

            html, body, [class*="css"] {
                font-family: 'Manrope', sans-serif;
            }

            h1, h2, h3, h4 {
                font-family: 'Space Grotesk', sans-serif !important;
            }

            .stApp {
                background:
                    radial-gradient(circle at 12% 22%, rgba(138, 215, 255, 0.35) 0%, rgba(138, 215, 255, 0) 34%),
                    radial-gradient(circle at 84% 9%, rgba(255, 224, 169, 0.28) 0%, rgba(255, 224, 169, 0) 32%),
                    linear-gradient(180deg, #f8fcff 0%, #eef7ff 100%);
            }

            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}

            .hero-banner {
                background: linear-gradient(120deg, #0b5ea8 0%, #2ea8d7 50%, #56cfe1 100%);
                border-radius: 22px;
                padding: 1.4rem 1.6rem;
                color: #ffffff;
                box-shadow: 0 14px 32px rgba(11, 94, 168, 0.22);
                margin-bottom: 1rem;
                border: 1px solid rgba(255, 255, 255, 0.28);
            }

            .hero-banner h1 {
                margin: 0;
                font-size: 2.05rem;
                font-weight: 700;
                letter-spacing: 0.2px;
            }

            .hero-banner p {
                margin: 0.45rem 0 0;
                font-size: 1.0rem;
                opacity: 0.94;
            }

            .card {
                background: #e8f5ff;
                border: 1px solid #c9e8ff;
                border-radius: 18px;
                padding: 0.95rem 1rem;
                margin-bottom: 0.8rem;
                box-shadow: 0 4px 18px rgba(77, 151, 205, 0.12);
            }

            .card h4 {
                margin-top: 0;
                margin-bottom: 0.5rem;
                color: #123d62;
            }

            .card p {
                margin: 0.15rem 0;
                color: #1e4f78;
                font-size: 0.95rem;
                line-height: 1.4;
            }

            .metric-box {
                border-radius: 16px;
                padding: 0.9rem 1rem;
                margin-bottom: 0.8rem;
                color: #10334f;
                border: 1px solid rgba(20, 74, 111, 0.12);
                box-shadow: 0 6px 20px rgba(0, 0, 0, 0.07);
            }

            .metric-box h5 {
                margin: 0;
                font-size: 0.9rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.5px;
                opacity: 0.9;
            }

            .metric-box h3 {
                margin: 0.3rem 0 0;
                font-size: 1.45rem;
                line-height: 1.2;
            }

            .metric-blue {background: #dff1ff;}
            .metric-teal {background: #dcf8f2;}
            .metric-sand {background: #fff2db;}
            .metric-lavender {background: #ece8ff;}
            .metric-rose {background: #ffe4eb;}
            .metric-gray {background: #edf4fa;}
            .metric-total {
                background: linear-gradient(120deg, #0b5ea8 0%, #2ea8d7 100%);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 0.25);
            }

            section[data-testid="stSidebar"] .stButton > button {
                width: 100%;
                min-height: 54px;
                border-radius: 14px;
                border: none;
                font-size: 1.08rem;
                font-weight: 800;
                background: linear-gradient(120deg, #0076d6 0%, #00a6d8 100%);
                color: #ffffff;
                box-shadow: 0 10px 20px rgba(0, 118, 214, 0.25);
            }

            section[data-testid="stSidebar"] .stButton > button:hover {
                transform: translateY(-1px);
                box-shadow: 0 14px 24px rgba(0, 118, 214, 0.3);
            }

            @media (max-width: 900px) {
                .hero-banner {
                    padding: 1rem 1.1rem;
                }

                .hero-banner h1 {
                    font-size: 1.6rem;
                }

                .metric-box h3 {
                    font-size: 1.2rem;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    """Render the top hero section with title and subtitle."""
    st.markdown(
        """
        <div class="hero-banner">
            <h1>✈️ AI Travel Planning Agent</h1>
            <p>Plan your perfect getaway with personalized itineraries, stay recommendations, and smart budget guidance.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def calculate_trip_days(start_date: dt.date, end_date: dt.date) -> int:
    """Calculate the inclusive number of travel days between two dates."""
    return (end_date - start_date).days + 1


def format_inr(value: Any) -> str:
    """Format numeric values into INR-like comma-separated output."""
    amount = safe_int(value)
    return f"{amount:,.0f}"


def safe_int(value: Any, default: int = 0) -> int:
    """Safely convert a value to integer and fallback on failure."""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely convert a value to float and fallback on failure."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_str(value: Any, default: str = "") -> str:
    """Safely convert a value to string with whitespace stripped."""
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def esc(value: Any) -> str:
    """Escape HTML-sensitive text so user-facing cards remain safe."""
    return html.escape(str(value))


def collect_user_inputs() -> Tuple[Dict[str, Any], bool]:
    """Render sidebar input widgets and return user inputs with submit action."""
    st.sidebar.header("Trip Preferences")

    default_start = dt.date.today() + dt.timedelta(days=14)
    default_end = default_start + dt.timedelta(days=4)

    destination = st.sidebar.text_input("Destination", value="Goa, India", placeholder="e.g., Goa, India")
    origin_city = st.sidebar.text_input("Origin City", value="Mumbai", placeholder="e.g., Mumbai")
    travel_start_date = st.sidebar.date_input("Travel Start Date", value=default_start)
    travel_end_date = st.sidebar.date_input("Travel End Date", value=default_end)
    total_budget_inr = st.sidebar.slider("Total Budget in INR", 5000, 500000, 75000, 5000)
    number_of_travelers = st.sidebar.number_input("Number of Travelers", min_value=1, max_value=10, value=2, step=1)
    travel_style = st.sidebar.selectbox("Travel Style", options=["Budget", "Standard", "Luxury"], index=1)
    interests = st.sidebar.multiselect(
        "Interests",
        options=list(INTEREST_OPTIONS),
        default=["Beach", "Food", "Nature"],
    )
    accommodation_type = st.sidebar.radio("Accommodation Type", options=["Hotel", "Hostel", "Resort", "Airbnb"])
    include_flights = st.sidebar.checkbox("Include Flights?", value=True)
    special_requirements = st.sidebar.text_area(
        "Special Requirements",
        placeholder="Mention dietary preferences, accessibility, health needs, kid-friendly requests, etc.",
        height=100,
    )

    generate_clicked = st.sidebar.button("🧳 Generate My Travel Plan", use_container_width=True)

    user_inputs: Dict[str, Any] = {
        "destination": destination,
        "origin_city": origin_city,
        "start_date": travel_start_date,
        "end_date": travel_end_date,
        "budget_inr": total_budget_inr,
        "travelers": number_of_travelers,
        "travel_style": travel_style,
        "interests": interests,
        "accommodation_type": accommodation_type,
        "include_flights": include_flights,
        "special_requirements": special_requirements,
    }
    return user_inputs, generate_clicked


def validate_user_inputs(user_inputs: Dict[str, Any]) -> List[str]:
    """Validate required input fields and return a list of user-facing errors."""
    errors: List[str] = []

    if not safe_str(user_inputs.get("destination")):
        errors.append("Please enter a destination before generating a plan.")

    start_date = user_inputs.get("start_date")
    end_date = user_inputs.get("end_date")
    if isinstance(start_date, dt.date) and isinstance(end_date, dt.date):
        if end_date <= start_date:
            errors.append("Travel End Date must be later than Travel Start Date.")
    else:
        errors.append("Please provide valid start and end travel dates.")

    return errors


def budget_warning_message(user_inputs: Dict[str, Any]) -> Optional[str]:
    """Return a warning when budget is lower than a simple baseline recommendation."""
    start_date = user_inputs.get("start_date")
    end_date = user_inputs.get("end_date")
    if not isinstance(start_date, dt.date) or not isinstance(end_date, dt.date) or end_date <= start_date:
        return None

    days = calculate_trip_days(start_date, end_date)
    travelers = safe_int(user_inputs.get("travelers"), 1)
    budget = safe_int(user_inputs.get("budget_inr"), 0)
    suggested_minimum = 5000 * days * travelers

    if budget < suggested_minimum:
        return (
            f"Budget check: A comfortable estimate is around ₹{format_inr(suggested_minimum)} "
            f"for this trip. Your selected budget may be tight."
        )
    return None


def get_active_provider() -> Tuple[str, str]:
    """Return provider name and API key priority: OpenAI, then Gemini, else demo mode."""
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    google_key = os.getenv("GOOGLE_API_KEY", "").strip()

    if openai_key:
        return "openai", openai_key
    if google_key:
        return "gemini", google_key
    return "demo", ""


def build_travel_prompt(user_inputs: Dict[str, Any], strict_json: bool = False) -> str:
    """Build a detailed structured prompt for LLM itinerary generation."""
    trip_days = calculate_trip_days(user_inputs["start_date"], user_inputs["end_date"])
    interests = ", ".join(user_inputs.get("interests", [])) or "General sightseeing"
    special_needs = safe_str(user_inputs.get("special_requirements"), "None")

    schema_template = {
        "destination_overview": "string",
        "best_time_to_visit": "string",
        "itinerary": [
            {
                "day": 1,
                "date": "string",
                "theme": "string",
                "morning": {
                    "activity": "",
                    "description": "",
                    "duration": "",
                    "cost_inr": 0,
                    "emoji": "",
                },
                "afternoon": {
                    "activity": "",
                    "description": "",
                    "duration": "",
                    "cost_inr": 0,
                    "emoji": "",
                },
                "evening": {
                    "activity": "",
                    "description": "",
                    "duration": "",
                    "cost_inr": 0,
                    "emoji": "",
                },
            }
        ],
        "hotels": [
            {
                "name": "",
                "type": "",
                "price_per_night_inr": 0,
                "rating": 0.0,
                "amenities": [],
                "why_recommended": "",
            }
        ],
        "budget_breakdown": {
            "flights_inr": 0,
            "accommodation_inr": 0,
            "food_inr": 0,
            "activities_inr": 0,
            "transport_inr": 0,
            "miscellaneous_inr": 0,
            "total_inr": 0,
        },
        "travel_tips": {
            "local_transport": [],
            "must_try_foods": [],
            "cultural_tips": [],
            "packing_checklist": [],
            "emergency_contacts": {},
        },
    }

    strict_line = "CRITICAL: Output must be raw JSON only. Start with { and end with }."
    if not strict_json:
        strict_line = "Return only valid JSON without code fences, markdown, or extra text."

    return f"""
Create a personalized travel plan based on this user profile:
- Destination: {user_inputs['destination']}
- Origin city: {user_inputs['origin_city']}
- Travel start date: {user_inputs['start_date'].isoformat()}
- Travel end date: {user_inputs['end_date'].isoformat()}
- Total budget (INR): {safe_int(user_inputs['budget_inr'])}
- Number of travelers: {safe_int(user_inputs['travelers'])}
- Travel style: {user_inputs['travel_style']}
- Interests: {interests}
- Preferred accommodation: {user_inputs['accommodation_type']}
- Include flights: {"Yes" if user_inputs['include_flights'] else "No"}
- Special requirements: {special_needs}

You must:
1. Act as an expert AI Travel Planning Agent.
2. Keep recommendations practical, realistic, and matched to style + budget.
3. Generate exactly {trip_days} itinerary days.
4. Provide exactly 3 hotel/stay options.
5. Ensure all costs are in INR.
6. Ensure budget_breakdown.total_inr equals the sum of all listed budget components.
7. Include 5 must-try local foods in travel_tips.must_try_foods.
8. Include emergency_contacts with keys: police, ambulance, tourist_helpline.
9. Keep all fields non-empty and useful.
10. {strict_line}

Return JSON in this schema:
{json.dumps(schema_template, indent=2)}
""".strip()


def call_openai_model(prompt: str, api_key: str) -> str:
    """Call OpenAI GPT model and return the raw text response."""
    if OpenAI is None:
        raise RuntimeError("OpenAI package is unavailable. Install dependencies from requirements.txt.")

    client = OpenAI(api_key=api_key, timeout=60.0)

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.35,
            response_format={"type": "json_object"},
        )
    except Exception as exc:
        message = str(exc).lower()
        if "timeout" in message or "timed out" in message:
            raise TimeoutError("OpenAI request timed out.") from exc
        raise

    content = response.choices[0].message.content if response.choices else ""
    if not content:
        raise ValueError("OpenAI returned an empty response.")
    return content


def extract_gemini_text(response: Any) -> str:
    """Extract plain text output from Gemini response objects."""
    if hasattr(response, "text") and safe_str(getattr(response, "text")):
        return str(response.text)

    fragments: List[str] = []
    for candidate in getattr(response, "candidates", []) or []:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", []) if content is not None else []
        for part in parts:
            text = safe_str(getattr(part, "text", ""))
            if text:
                fragments.append(text)

    if fragments:
        return "\n".join(fragments)

    raise ValueError("Gemini returned no readable text.")


def call_gemini_model(prompt: str, api_key: str) -> str:
    """Call Gemini model and return the raw text response."""
    if genai is None:
        raise RuntimeError("google-generativeai package is unavailable. Install dependencies from requirements.txt.")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-pro")

    try:
        response = model.generate_content(
            prompt,
            generation_config={"temperature": 0.35},
            request_options={"timeout": 60},
        )
    except Exception as exc:
        message = str(exc).lower()
        if "timeout" in message or "timed out" in message:
            raise TimeoutError("Gemini request timed out.") from exc
        raise

    return extract_gemini_text(response)


def call_llm(provider: str, api_key: str, prompt: str) -> str:
    """Route prompt to the selected LLM provider and return raw output text."""
    if provider == "openai":
        return call_openai_model(prompt, api_key)
    if provider == "gemini":
        return call_gemini_model(prompt, api_key)
    raise ValueError("No LLM provider available.")


def parse_plan_json(raw_text: str) -> Dict[str, Any]:
    """Parse LLM response text into JSON dictionary with defensive cleanup."""
    candidate = safe_str(raw_text)
    if not candidate:
        raise ValueError("Received empty response from model.")

    if "```" in candidate:
        candidate = candidate.replace("```json", "```").replace("```JSON", "```")
        chunks = [chunk.strip() for chunk in candidate.split("```") if chunk.strip()]
        candidate = max(chunks, key=len) if chunks else candidate

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("Model output did not contain valid JSON boundaries.")
        snippet = candidate[start : end + 1]
        try:
            parsed = json.loads(snippet)
        except json.JSONDecodeError as exc:
            raise ValueError("Model output was not valid JSON.") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Model output JSON must be an object.")

    return parsed


def normalize_string_list(values: Any, fallback: Tuple[str, ...]) -> List[str]:
    """Normalize incoming data into a clean list of non-empty strings."""
    items: List[str] = []
    if isinstance(values, list):
        for item in values:
            text = safe_str(item)
            if text:
                items.append(text)
    return items if items else list(fallback)


def normalize_activity(activity: Any) -> Dict[str, Any]:
    """Normalize one itinerary activity object with safe defaults."""
    source = activity if isinstance(activity, dict) else {}
    return {
        "activity": safe_str(source.get("activity"), "Explore local highlights"),
        "description": safe_str(source.get("description"), "Enjoy an easy-paced travel experience."),
        "duration": safe_str(source.get("duration"), "2-3 hours"),
        "cost_inr": safe_int(source.get("cost_inr"), 0),
        "emoji": safe_str(source.get("emoji"), "🧭"),
    }


def normalize_day(day_data: Any, day_number: int, base_date: dt.date) -> Dict[str, Any]:
    """Normalize one itinerary day record and fill missing sections."""
    source = day_data if isinstance(day_data, dict) else {}
    computed_date = base_date + dt.timedelta(days=day_number - 1)

    return {
        "day": safe_int(source.get("day"), day_number),
        "date": safe_str(source.get("date"), computed_date.isoformat()),
        "theme": safe_str(source.get("theme"), "Signature experiences"),
        "morning": normalize_activity(source.get("morning")),
        "afternoon": normalize_activity(source.get("afternoon")),
        "evening": normalize_activity(source.get("evening")),
    }


def normalize_hotel(hotel_data: Any, index: int, fallback_type: str) -> Dict[str, Any]:
    """Normalize one hotel recommendation object with minimum useful details."""
    source = hotel_data if isinstance(hotel_data, dict) else {}
    amenities = normalize_string_list(source.get("amenities"), ("Wi-Fi", "Clean rooms", "Great location"))

    rating = safe_float(source.get("rating"), 4.0)
    rating = max(1.0, min(5.0, rating))

    return {
        "name": safe_str(source.get("name"), f"Recommended Stay {index}"),
        "type": safe_str(source.get("type"), fallback_type),
        "price_per_night_inr": safe_int(source.get("price_per_night_inr"), 3500),
        "rating": round(rating, 1),
        "amenities": amenities,
        "why_recommended": safe_str(
            source.get("why_recommended"),
            "Balanced pick for location, comfort, and overall value.",
        ),
    }


def normalize_budget(budget_data: Any) -> Dict[str, int]:
    """Normalize and reconcile budget values so totals remain consistent."""
    source = budget_data if isinstance(budget_data, dict) else {}

    normalized = {
        "flights_inr": max(0, safe_int(source.get("flights_inr"), 0)),
        "accommodation_inr": max(0, safe_int(source.get("accommodation_inr"), 0)),
        "food_inr": max(0, safe_int(source.get("food_inr"), 0)),
        "activities_inr": max(0, safe_int(source.get("activities_inr"), 0)),
        "transport_inr": max(0, safe_int(source.get("transport_inr"), 0)),
        "miscellaneous_inr": max(0, safe_int(source.get("miscellaneous_inr"), 0)),
        "total_inr": max(0, safe_int(source.get("total_inr"), 0)),
    }

    total_components = (
        normalized["flights_inr"]
        + normalized["accommodation_inr"]
        + normalized["food_inr"]
        + normalized["activities_inr"]
        + normalized["transport_inr"]
        + normalized["miscellaneous_inr"]
    )

    if normalized["total_inr"] <= 0 or abs(normalized["total_inr"] - total_components) > 500:
        normalized["total_inr"] = total_components

    return normalized


def normalize_travel_tips(tips_data: Any) -> Dict[str, Any]:
    """Normalize travel tips object and ensure required sections are present."""
    source = tips_data if isinstance(tips_data, dict) else {}

    local_transport = normalize_string_list(
        source.get("local_transport"),
        ("Prepaid taxis", "Ride-hailing apps", "Local buses"),
    )

    must_try_foods = normalize_string_list(
        source.get("must_try_foods"),
        (
            "Goan fish curry",
            "Prawn balchao",
            "Bebinca",
            "Chicken cafreal",
            "Poi bread",
        ),
    )
    while len(must_try_foods) < 5:
        must_try_foods.append(f"Local specialty {len(must_try_foods) + 1}")
    must_try_foods = must_try_foods[:5]

    cultural_tips = normalize_string_list(
        source.get("cultural_tips"),
        (
            "Dress modestly at religious places.",
            "Confirm prices before booking cabs.",
            "Carry cash for small local shops.",
        ),
    )

    packing_checklist = normalize_string_list(
        source.get("packing_checklist"),
        (
            "Light cotton clothes",
            "Sunscreen and sunglasses",
            "Comfortable walking footwear",
            "Reusable water bottle",
            "Travel documents and IDs",
        ),
    )

    contacts_source = source.get("emergency_contacts") if isinstance(source.get("emergency_contacts"), dict) else {}
    emergency_contacts = {
        "police": safe_str(contacts_source.get("police"), "100"),
        "ambulance": safe_str(contacts_source.get("ambulance"), "108"),
        "tourist_helpline": safe_str(contacts_source.get("tourist_helpline"), "1363"),
    }

    return {
        "local_transport": local_transport,
        "must_try_foods": must_try_foods,
        "cultural_tips": cultural_tips,
        "packing_checklist": packing_checklist,
        "emergency_contacts": emergency_contacts,
    }


def normalize_plan(raw_plan: Dict[str, Any], user_inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize the full travel plan object to the expected schema."""
    start_date = user_inputs["start_date"]
    end_date = user_inputs["end_date"]
    trip_days = calculate_trip_days(start_date, end_date)

    itinerary_source = raw_plan.get("itinerary") if isinstance(raw_plan.get("itinerary"), list) else []
    itinerary: List[Dict[str, Any]] = []
    for index in range(trip_days):
        item = itinerary_source[index] if index < len(itinerary_source) else {}
        itinerary.append(normalize_day(item, index + 1, start_date))

    hotels_source = raw_plan.get("hotels") if isinstance(raw_plan.get("hotels"), list) else []
    hotels: List[Dict[str, Any]] = []
    for index in range(3):
        item = hotels_source[index] if index < len(hotels_source) else {}
        hotels.append(normalize_hotel(item, index + 1, user_inputs.get("accommodation_type", "Hotel")))

    budget = normalize_budget(raw_plan.get("budget_breakdown"))
    travel_tips = normalize_travel_tips(raw_plan.get("travel_tips"))

    destination = safe_str(user_inputs.get("destination"), "your destination")
    overview_default = f"A curated {trip_days}-day plan for {destination}, tailored to your preferences."

    return {
        "destination_overview": safe_str(raw_plan.get("destination_overview"), overview_default),
        "best_time_to_visit": safe_str(raw_plan.get("best_time_to_visit"), "Check seasonal weather and local events before booking."),
        "itinerary": itinerary,
        "hotels": hotels,
        "budget_breakdown": budget,
        "travel_tips": travel_tips,
    }


def get_mock_goa_plan(user_inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Return a hardcoded 5-day Goa demo plan for no-key fallback mode."""
    start_date = user_inputs["start_date"]
    demo_end_date = start_date + dt.timedelta(days=4)
    travelers = max(1, safe_int(user_inputs.get("travelers"), 1))
    include_flights = bool(user_inputs.get("include_flights", True))
    style = user_inputs.get("travel_style", "Standard")

    style_multiplier = {"Budget": 0.8, "Standard": 1.0, "Luxury": 1.9}.get(style, 1.0)
    flights = int(6500 * travelers) if include_flights else 0
    accommodation = int(4300 * 4 * style_multiplier)
    food = int(1400 * 5 * travelers * style_multiplier)
    activities = int(2600 * travelers * style_multiplier)
    transport = int(3500 * style_multiplier)
    misc = int(0.1 * (flights + accommodation + food + activities + transport))
    total = flights + accommodation + food + activities + transport + misc

    dates = [(start_date + dt.timedelta(days=i)).isoformat() for i in range(5)]

    mock_raw = {
        "destination_overview": (
            "Goa is a vibrant coastal destination blending beaches, Portuguese heritage, "
            "seafood, nightlife, and laid-back culture."
        ),
        "best_time_to_visit": "November to February offers pleasant weather, festivals, and beach-friendly temperatures.",
        "itinerary": [
            {
                "day": 1,
                "date": dates[0],
                "theme": "Arrival + North Goa Highlights",
                "morning": {
                    "activity": "Arrive and check in",
                    "description": "Airport transfer and relaxed check-in with welcome refreshments.",
                    "duration": "2-3 hours",
                    "cost_inr": 1200,
                    "emoji": "🛬",
                },
                "afternoon": {
                    "activity": "Calangute and Baga beach circuit",
                    "description": "Walk the coastline, try light water activities, and capture sunset points.",
                    "duration": "3-4 hours",
                    "cost_inr": 1800,
                    "emoji": "🏖️",
                },
                "evening": {
                    "activity": "Beach shacks and live music",
                    "description": "Enjoy seafood dinner and acoustic beachside performances.",
                    "duration": "2-3 hours",
                    "cost_inr": 2000,
                    "emoji": "🎶",
                },
            },
            {
                "day": 2,
                "date": dates[1],
                "theme": "Adventure + Fort Views",
                "morning": {
                    "activity": "Water sports at Candolim",
                    "description": "Parasailing or jet-ski package with safety briefings.",
                    "duration": "2-3 hours",
                    "cost_inr": 3500,
                    "emoji": "🌊",
                },
                "afternoon": {
                    "activity": "Aguada Fort exploration",
                    "description": "Visit the fort and lighthouse for panoramic Arabian Sea views.",
                    "duration": "2 hours",
                    "cost_inr": 700,
                    "emoji": "🏰",
                },
                "evening": {
                    "activity": "Night market stroll",
                    "description": "Browse handicrafts, local snacks, and street performances.",
                    "duration": "2-3 hours",
                    "cost_inr": 1500,
                    "emoji": "🛍️",
                },
            },
            {
                "day": 3,
                "date": dates[2],
                "theme": "Culture + Old Goa",
                "morning": {
                    "activity": "Basilica of Bom Jesus",
                    "description": "Visit UNESCO heritage churches and learn about colonial history.",
                    "duration": "2 hours",
                    "cost_inr": 600,
                    "emoji": "⛪",
                },
                "afternoon": {
                    "activity": "Fontainhas heritage walk",
                    "description": "Guided walk through colorful Portuguese-style neighborhoods.",
                    "duration": "2-3 hours",
                    "cost_inr": 1200,
                    "emoji": "🎨",
                },
                "evening": {
                    "activity": "River cruise on Mandovi",
                    "description": "Sunset cruise with cultural dance and music.",
                    "duration": "2 hours",
                    "cost_inr": 2200,
                    "emoji": "🚤",
                },
            },
            {
                "day": 4,
                "date": dates[3],
                "theme": "South Goa Relaxation",
                "morning": {
                    "activity": "Colva beach leisure",
                    "description": "Slow morning by quieter beaches with cafe hopping.",
                    "duration": "2-3 hours",
                    "cost_inr": 1000,
                    "emoji": "🌴",
                },
                "afternoon": {
                    "activity": "Spice plantation tour",
                    "description": "Guided plantation walk with traditional Goan lunch.",
                    "duration": "3 hours",
                    "cost_inr": 2600,
                    "emoji": "🌿",
                },
                "evening": {
                    "activity": "Wellness session",
                    "description": "Relax with an Ayurvedic massage or yoga session.",
                    "duration": "1-2 hours",
                    "cost_inr": 2400,
                    "emoji": "🧘",
                },
            },
            {
                "day": 5,
                "date": dates[4],
                "theme": "Food Trail + Departure",
                "morning": {
                    "activity": "Local breakfast trail",
                    "description": "Taste poi bread, chorizo pav, and local bakery favorites.",
                    "duration": "1-2 hours",
                    "cost_inr": 900,
                    "emoji": "🍽️",
                },
                "afternoon": {
                    "activity": "Souvenir shopping",
                    "description": "Pick cashews, spices, and local artisan products.",
                    "duration": "2 hours",
                    "cost_inr": 1600,
                    "emoji": "🧺",
                },
                "evening": {
                    "activity": "Checkout and departure",
                    "description": "Hotel checkout and transfer to airport/railway station.",
                    "duration": "2 hours",
                    "cost_inr": 1000,
                    "emoji": "🛫",
                },
            },
        ],
        "hotels": [
            {
                "name": "Azure Palm Resort",
                "type": "Resort",
                "price_per_night_inr": int(5200 * style_multiplier),
                "rating": 4.5,
                "amenities": ["Pool", "Breakfast", "Beach access", "Free Wi-Fi"],
                "why_recommended": "Great for beach lovers with balanced comfort and easy transport access.",
            },
            {
                "name": "Casa Marina Boutique",
                "type": "Hotel",
                "price_per_night_inr": int(4300 * style_multiplier),
                "rating": 4.3,
                "amenities": ["Central location", "Family rooms", "Restaurant", "Airport pickup"],
                "why_recommended": "Strong location value for mixed culture + nightlife itinerary.",
            },
            {
                "name": "Nomad Bay Stays",
                "type": "Airbnb",
                "price_per_night_inr": int(3200 * style_multiplier),
                "rating": 4.2,
                "amenities": ["Kitchenette", "Work desk", "Self check-in", "Scooter rentals nearby"],
                "why_recommended": "Best for flexible travelers who want local neighborhood vibes.",
            },
        ],
        "budget_breakdown": {
            "flights_inr": flights,
            "accommodation_inr": accommodation,
            "food_inr": food,
            "activities_inr": activities,
            "transport_inr": transport,
            "miscellaneous_inr": misc,
            "total_inr": total,
        },
        "travel_tips": {
            "local_transport": [
                "Book prepaid taxis from official stands.",
                "Use app-based cabs for transparent fares.",
                "Rent a scooter only with valid license and helmet.",
            ],
            "must_try_foods": [
                "Goan fish curry rice",
                "Prawn balchao",
                "Chicken cafreal",
                "Bebinca dessert",
                "Poi with recheado fillings",
            ],
            "cultural_tips": [
                "Respect church and temple dress codes.",
                "Ask before photographing locals.",
                "Follow beach safety flags and lifeguard notices.",
            ],
            "packing_checklist": [
                "Breathable cotton outfits",
                "Sunscreen SPF 50+",
                "Flip-flops and walking shoes",
                "Reusable water bottle",
                "Light rain jacket",
            ],
            "emergency_contacts": {
                "police": "100",
                "ambulance": "108",
                "tourist_helpline": "1363",
            },
        },
    }

    demo_inputs = dict(user_inputs)
    demo_inputs["destination"] = "Goa, India"
    demo_inputs["start_date"] = start_date
    demo_inputs["end_date"] = demo_end_date
    return normalize_plan(mock_raw, demo_inputs)


def generate_travel_plan(user_inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Generate the travel plan via LLM with one strict retry on JSON parsing failure."""
    provider, api_key = get_active_provider()

    if provider == "demo":
        return get_mock_goa_plan(user_inputs)

    prompt = build_travel_prompt(user_inputs, strict_json=False)
    raw_response = call_llm(provider, api_key, prompt)

    try:
        parsed = parse_plan_json(raw_response)
    except ValueError:
        strict_prompt = build_travel_prompt(user_inputs, strict_json=True)
        raw_retry = call_llm(provider, api_key, strict_prompt)
        parsed = parse_plan_json(raw_retry)

    return normalize_plan(parsed, user_inputs)


def format_plan_markdown(plan: Dict[str, Any], user_inputs: Dict[str, Any], is_demo_mode: bool) -> str:
    """Format the generated plan into a markdown export string."""
    destination = safe_str(user_inputs.get("destination"), "Trip")
    start = user_inputs["start_date"].isoformat()
    end = user_inputs["end_date"].isoformat()

    lines: List[str] = [
        f"# AI Travel Plan: {destination}",
        "",
        f"Travel window: {start} to {end}",
        f"Travelers: {safe_int(user_inputs.get('travelers'), 1)}",
        f"Style: {safe_str(user_inputs.get('travel_style'), 'Standard')}",
        "",
    ]

    if is_demo_mode:
        lines.append("[Demo Mode] This itinerary is from the built-in 5-day Goa mock response.")
        lines.append("")

    lines.extend(
        [
            "## Destination Overview",
            plan.get("destination_overview", ""),
            "",
            "## Best Time to Visit",
            plan.get("best_time_to_visit", ""),
            "",
            "## Day-by-Day Itinerary",
        ]
    )

    for day in plan.get("itinerary", []):
        lines.append("")
        lines.append(f"### Day {day.get('day')} - {day.get('date')} ({day.get('theme')})")
        for slot in ("morning", "afternoon", "evening"):
            activity = day.get(slot, {})
            lines.append(
                f"- {slot.title()}: {activity.get('emoji', '🧭')} {activity.get('activity', '')} | "
                f"{activity.get('duration', '')} | ₹{format_inr(activity.get('cost_inr', 0))}"
            )
            lines.append(f"  {activity.get('description', '')}")

    lines.extend(["", "## Recommended Stays"])
    for hotel in plan.get("hotels", []):
        amenities = ", ".join(hotel.get("amenities", []))
        lines.append(
            f"- {hotel.get('name')} ({hotel.get('type')}) | ₹{format_inr(hotel.get('price_per_night_inr', 0))}/night | "
            f"Rating: {hotel.get('rating')}/5"
        )
        lines.append(f"  Amenities: {amenities}")
        lines.append(f"  Why: {hotel.get('why_recommended')}")

    budget = plan.get("budget_breakdown", {})
    lines.extend(
        [
            "",
            "## Budget Breakdown (INR)",
            f"- Flights: ₹{format_inr(budget.get('flights_inr', 0))}",
            f"- Accommodation: ₹{format_inr(budget.get('accommodation_inr', 0))}",
            f"- Food & Dining: ₹{format_inr(budget.get('food_inr', 0))}",
            f"- Activities: ₹{format_inr(budget.get('activities_inr', 0))}",
            f"- Local Transport: ₹{format_inr(budget.get('transport_inr', 0))}",
            f"- Miscellaneous: ₹{format_inr(budget.get('miscellaneous_inr', 0))}",
            f"- TOTAL: ₹{format_inr(budget.get('total_inr', 0))}",
            "",
            "## Travel Tips",
            f"- Local Transport: {', '.join(plan.get('travel_tips', {}).get('local_transport', []))}",
            f"- Must-Try Foods: {', '.join(plan.get('travel_tips', {}).get('must_try_foods', []))}",
            f"- Cultural Tips: {' | '.join(plan.get('travel_tips', {}).get('cultural_tips', []))}",
            f"- Packing Checklist: {', '.join(plan.get('travel_tips', {}).get('packing_checklist', []))}",
        ]
    )

    contacts = plan.get("travel_tips", {}).get("emergency_contacts", {})
    lines.append(
        "- Emergency Contacts: "
        f"Police {contacts.get('police', 'N/A')}, "
        f"Ambulance {contacts.get('ambulance', 'N/A')}, "
        f"Tourist Helpline {contacts.get('tourist_helpline', 'N/A')}"
    )

    return "\n".join(lines)


def render_activity_card(label: str, activity: Dict[str, Any]) -> None:
    """Render one activity card inside itinerary day sections."""
    st.markdown(
        f"""
        <div class="card">
            <h4>{esc(activity.get('emoji', '🧭'))} {esc(label)}: {esc(activity.get('activity', 'Activity'))}</h4>
            <p>{esc(activity.get('description', ''))}</p>
            <p><strong>Duration:</strong> {esc(activity.get('duration', ''))}</p>
            <p><strong>Estimated Cost:</strong> ₹{esc(format_inr(activity.get('cost_inr', 0)))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_itinerary_tab(plan: Dict[str, Any]) -> None:
    """Render the itinerary tab with day-level expanders and activity cards."""
    st.markdown(
        f"""
        <div class="card">
            <h4>Destination Overview</h4>
            <p>{esc(plan.get('destination_overview', ''))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    itinerary = plan.get("itinerary", [])
    for day in itinerary:
        title = f"Day {day.get('day')} - {day.get('date')} | {day.get('theme')}"
        with st.expander(title, expanded=safe_int(day.get("day"), 1) == 1):
            col1, col2, col3 = st.columns(3)
            with col1:
                render_activity_card("Morning", day.get("morning", {}))
            with col2:
                render_activity_card("Afternoon", day.get("afternoon", {}))
            with col3:
                render_activity_card("Evening", day.get("evening", {}))


def render_accommodation_tab(plan: Dict[str, Any]) -> None:
    """Render accommodation recommendations using a three-column card grid."""
    hotels = plan.get("hotels", [])
    columns = st.columns(3)

    for idx, hotel in enumerate(hotels[:3]):
        with columns[idx]:
            stars = "⭐" * max(1, min(5, int(round(safe_float(hotel.get("rating"), 4.0)))))
            amenities = "".join([f"<li>{esc(item)}</li>" for item in hotel.get("amenities", [])])
            st.markdown(
                f"""
                <div class="card">
                    <h4>{esc(hotel.get('name', 'Recommended Stay'))}</h4>
                    <p><strong>Type:</strong> {esc(hotel.get('type', 'Hotel'))}</p>
                    <p><strong>Price:</strong> ₹{esc(format_inr(hotel.get('price_per_night_inr', 0)))}/night</p>
                    <p><strong>Rating:</strong> {esc(stars)} ({esc(hotel.get('rating', 0))}/5)</p>
                    <p><strong>Amenities:</strong></p>
                    <ul>{amenities}</ul>
                    <p><strong>Why it suits you:</strong> {esc(hotel.get('why_recommended', ''))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_budget_tab(plan: Dict[str, Any]) -> None:
    """Render budget metrics and a pie chart visualization."""
    budget = plan.get("budget_breakdown", {})

    metric_items = [
        ("Flights", "flights_inr", "metric-blue"),
        ("Accommodation", "accommodation_inr", "metric-teal"),
        ("Food & Dining", "food_inr", "metric-sand"),
        ("Activities", "activities_inr", "metric-lavender"),
        ("Local Transport", "transport_inr", "metric-rose"),
        ("Miscellaneous", "miscellaneous_inr", "metric-gray"),
    ]

    cols = st.columns(3)
    for idx, (label, key, class_name) in enumerate(metric_items):
        with cols[idx % 3]:
            st.markdown(
                f"""
                <div class="metric-box {class_name}">
                    <h5>{esc(label)}</h5>
                    <h3>₹{esc(format_inr(budget.get(key, 0)))}</h3>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        f"""
        <div class="metric-box metric-total">
            <h5>Total Trip Estimate</h5>
            <h3>₹{esc(format_inr(budget.get('total_inr', 0)))}</h3>
        </div>
        """,
        unsafe_allow_html=True,
    )

    chart_categories = [label for label, _, _ in metric_items]
    chart_values = [max(0, safe_int(budget.get(key, 0))) for _, key, _ in metric_items]

    fig = px.pie(
        names=chart_categories,
        values=chart_values,
        hole=0.45,
        color_discrete_sequence=["#4aa8ff", "#00b7a8", "#ffb84a", "#8f7fff", "#ff7096", "#6f8ea8"],
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(margin=dict(t=20, l=0, r=0, b=0), legend_title="", height=460)

    st.plotly_chart(fig, use_container_width=True)


def render_tips_tab(plan: Dict[str, Any]) -> None:
    """Render travel tips including food, etiquette, transport, and emergency contacts."""
    tips = plan.get("travel_tips", {})

    st.markdown(
        f"""
        <div class="card">
            <h4>Best Time to Visit</h4>
            <p>{esc(plan.get('best_time_to_visit', ''))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Local Transport Options")
        for item in tips.get("local_transport", []):
            st.write(f"- {item}")

        st.markdown("#### Must-Try Local Foods")
        for food in tips.get("must_try_foods", []):
            st.write(f"- {food}")

    with col2:
        st.markdown("#### Cultural Etiquette Tips")
        for item in tips.get("cultural_tips", []):
            st.write(f"- {item}")

        st.markdown("#### Packing Checklist")
        for item in tips.get("packing_checklist", []):
            st.write(f"- {item}")

    contacts = tips.get("emergency_contacts", {})
    st.markdown("#### Emergency Contacts")
    st.write(f"- Police: {contacts.get('police', 'N/A')}")
    st.write(f"- Ambulance: {contacts.get('ambulance', 'N/A')}")
    st.write(f"- Tourist Helpline: {contacts.get('tourist_helpline', 'N/A')}")


def slugify_filename(text: str) -> str:
    """Create a safe filename slug from free-text destination names."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", safe_str(text, "travel_plan").lower()).strip("_")
    return cleaned or "travel_plan"


def render_export_tab(plan: Dict[str, Any], markdown_text: str, destination: str) -> None:
    """Render export preview and downloadable text file for the itinerary."""
    st.code(markdown_text, language="markdown")
    file_name = f"{slugify_filename(destination)}_travel_plan.txt"
    st.download_button(
        "⬇️ Download Plan as .txt",
        data=markdown_text,
        file_name=file_name,
        mime="text/plain",
        use_container_width=False,
    )


def render_landing_state() -> None:
    """Render friendly landing guidance before any plan is generated."""
    st.info(
        "🧭 Ready to plan your trip?\n\n"
        "1. Fill your travel preferences in the sidebar.\n"
        "2. Click **🧳 Generate My Travel Plan**.\n"
        "3. Explore your itinerary, hotels, budget, and export options across tabs."
    )


def main() -> None:
    """Run the Streamlit app end-to-end."""
    initialize_session_state()
    inject_custom_css()
    render_hero()

    provider, _ = get_active_provider()
    if provider == "demo":
        st.warning("⚠️ Demo Mode — Add your API key in .env for real AI-generated plans")
        st.error(
            "No API key detected. Add OPENAI_API_KEY or GOOGLE_API_KEY in your .env file, "
            "then restart the app for live AI plans."
        )

    user_inputs, generate_clicked = collect_user_inputs()

    if generate_clicked:
        errors = validate_user_inputs(user_inputs)
        if errors:
            for err in errors:
                st.error(err)
        else:
            warning = budget_warning_message(user_inputs)
            if warning:
                st.warning(warning)

            with st.spinner("🤖 Your AI Travel Agent is planning your trip..."):
                try:
                    plan = generate_travel_plan(user_inputs)
                    st.session_state.generated_plan = plan
                    st.session_state.last_inputs = user_inputs
                    st.session_state.is_demo_mode = provider == "demo"
                    st.session_state.plan_markdown = format_plan_markdown(
                        plan,
                        user_inputs,
                        st.session_state.is_demo_mode,
                    )
                    st.success("Your personalized travel plan is ready!")
                except TimeoutError:
                    st.error("The AI request timed out. Please try again.")
                except ValueError as exc:
                    st.error(f"The model returned malformed JSON twice. Please retry. Details: {exc}")
                except Exception as exc:
                    st.error("Unexpected issue while generating your plan. Please try again.")
                    st.caption(f"Details: {exc}")

    if not st.session_state.generated_plan:
        render_landing_state()
        return

    if st.session_state.is_demo_mode:
        st.warning("⚠️ Demo Mode — Add your API key in .env for real AI-generated plans")

    plan = st.session_state.generated_plan
    export_markdown = st.session_state.plan_markdown
    last_inputs = st.session_state.last_inputs or user_inputs

    tabs = st.tabs([
        "📅 Itinerary",
        "🏨 Accommodation",
        "💰 Budget Breakdown",
        "🗺️ Travel Tips",
        "📋 Export Plan",
    ])

    with tabs[0]:
        render_itinerary_tab(plan)

    with tabs[1]:
        render_accommodation_tab(plan)

    with tabs[2]:
        render_budget_tab(plan)

    with tabs[3]:
        render_tips_tab(plan)

    with tabs[4]:
        render_export_tab(plan, export_markdown, safe_str(last_inputs.get("destination"), "travel_plan"))


if __name__ == "__main__":
    main()
