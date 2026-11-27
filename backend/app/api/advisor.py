from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.config import settings
from app.database import get_db, rows_to_dicts
from typing import Optional

router = APIRouter()

CITY_CRIME_PREFIX = {
    "Ahmedabad": "Ahmedabad", "Bengaluru": "Bengaluru", "Delhi": "Delhi",
    "Pune": "Pune", "Hyderabad": "Hyderabad", "Chennai": "Chennai",
    "Jaipur": "Jaipur", "Surat": "Surat", "Indore": "Indore",
    "Coimbatore": "Coimbatore", "Ghaziabad": "Ghaziabad",
}


class ChatRequest(BaseModel):
    message: str
    city: Optional[str] = None


def build_context(city: Optional[str], conn) -> str:
    cursor = conn.cursor()
    lines = ["=== MoveWise Data Summary ===\n"]

    cities_to_check = [city] if city else list(CITY_CRIME_PREFIX.keys())
    for c in cities_to_check:
        prefix = CITY_CRIME_PREFIX.get(c, c)
        try:
            cursor.execute("SELECT COUNT(*) FROM Transportation WHERE City = ?", c)
            t = cursor.fetchone()[0]
        except Exception:
            t = "N/A"
        try:
            cursor.execute("SELECT COUNT(*) FROM HealthCare WHERE City = ?", c)
            h = cursor.fetchone()[0]
        except Exception:
            h = "N/A"
        try:
            cursor.execute(
                "SELECT SUM(Total_Violent_Crimes), COUNT(DISTINCT Year) FROM Crime WHERE City LIKE ?",
                f"{prefix}%"
            )
            row = cursor.fetchone()
            cr_total, cr_years = (int(row[0]) if row[0] else 0), (row[1] or 0)
        except Exception:
            cr_total, cr_years = "N/A", 0

        lines.append(
            f"- {c}: {t} transport stops | {h} healthcare facilities | "
            f"{cr_total} total violent crimes ({cr_years} years of data)"
        )
    return "\n".join(lines)


@router.post("/chat")
async def chat(req: ChatRequest, conn=Depends(get_db)):
    """AI Migration Advisor powered by Gemini."""
    context = build_context(req.city, conn)

    system_prompt = f"""You are MoveWise AI, an evidence-based migration advisor for Indian cities.
You ONLY answer questions about city safety (crime indicators), transport accessibility, and healthcare access.
Base your answers on this real data from the MoveWise database (NCRB crime data + OpenStreetMap):

{context}

Important rules:
- Use ONLY the numbers above — never invent statistics
- Crime data is from NCRB (National Crime Records Bureau) — it reflects REPORTED crimes only
- A lower crime count does not necessarily mean a city is safer (reporting rates vary)
- Always mention data limitations when relevant
- Be helpful, friendly and concise
- Format your response clearly with line breaks
"""

    if not settings.GEMINI_API_KEY:
        return {
            "reply": (
                "⚙️ **AI Advisor not configured yet.**\n\n"
                "To enable it:\n"
                "1. Get a free Gemini API key at https://aistudio.google.com/apikey\n"
                "2. Add it to `backend/.env`:\n   `GEMINI_API_KEY=your-key-here`\n"
                "3. Restart the backend\n\n"
                f"**Meanwhile, here's your data:**\n\n{context}"
            ),
            "source": "no_key"
        }

    try:
        import google.generativeai as genai  # type: ignore
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=system_prompt
        )
        response = model.generate_content(req.message)
        return {
            "reply": response.text,
            "source": "gemini",
            "context_used": context
        }
    except ImportError:
        return {
            "reply": (
                "⚠️ **google-generativeai package not installed.**\n\n"
                "Run in PowerShell:\n"
                "```\npython -m pip install google-generativeai\n```\n\n"
                f"**Data summary:**\n\n{context}"
            ),
            "source": "no_package"
        }
    except Exception as e:
        return {
            "reply": f"Error calling AI: {str(e)}\n\n**Data:**\n\n{context}",
            "source": "data_fallback"
        }
