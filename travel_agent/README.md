# AI Travel Planning Agent (Streamlit)

A complete demonstration web app that builds personalized day-by-day travel itineraries using AI, including stay recommendations, budget estimation, travel tips, and exportable plans.

## Tech Stack

- Python 3.10+
- Streamlit
- OpenAI API (`gpt-4o`) or Google Gemini API
- Plotly
- python-dotenv
- requests

## Project Structure

travel_agent/
- app.py
- requirements.txt
- .env.example
- README.md

## Setup

1. Create and activate a Python environment (recommended).
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy environment template and add your key:

```bash
cp .env.example .env
```

Fill one of these keys in `.env`:

- `OPENAI_API_KEY=...`
- or `GOOGLE_API_KEY=...`

## Run the App

```bash
streamlit run app.py
```

## Demo Mode (No API Key)

If no API key is set, the app automatically loads a hardcoded **5-day Goa** mock response so every tab remains fully usable.

A warning is shown in UI:

- `⚠️ Demo Mode — Add your API key in .env for real AI-generated plans`

## What You Get

- Sidebar preference collection (destination, dates, budget, style, interests, flights, and more)
- Day-wise itinerary in expandable sections
- 3 accommodation recommendations in cards
- Budget metric grid + Plotly pie chart
- Local travel tips, foods, etiquette, emergency contacts, packing list
- Export tab with markdown preview and downloadable `.txt` itinerary

## Screenshot Description

The app opens with a **blue gradient hero header** titled "✈️ AI Travel Planning Agent," a **left sidebar input panel** with the large "🧳 Generate My Travel Plan" button, and a **five-tab main dashboard**:

1. 📅 Itinerary (expandable day cards for morning/afternoon/evening)
2. 🏨 Accommodation (3 stay cards in columns)
3. 💰 Budget Breakdown (colored metric boxes + pie chart)
4. 🗺️ Travel Tips (foods, etiquette, transport, packing, emergency numbers)
5. 📋 Export Plan (formatted markdown and download button)

## Notes

- The app validates destination and travel dates.
- It warns when budget may be insufficient using a simple per-day baseline.
- LLM JSON parsing includes a strict retry prompt for malformed responses.
