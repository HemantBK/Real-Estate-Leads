import csv
import io
from typing import List, Dict, Any
from utils.logger import get_logger

logger = get_logger("export")

CSV_COLUMNS = [
    "lead_id",
    "lead_type",
    "name",
    "phone",
    "email",
    "property_address",
    "city",
    "state",
    "zip_code",
    "property_type",
    "listing_price",
    "intent_signal",
    "urgency",
    "urgency_score",
    "quality_score",
    "timeline",
    "source",
    "source_url",
    "ai_summary",
    "date_found",
]


def leads_to_csv(leads: List[Dict[str, Any]]) -> str:
    """Convert leads to CSV string."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS, extrasaction="ignore")
    writer.writeheader()

    for lead in leads:
        # Flatten any nested values
        row = {}
        for col in CSV_COLUMNS:
            val = lead.get(col, "")
            if val is None:
                val = ""
            row[col] = str(val)
        writer.writerow(row)

    return output.getvalue()


def leads_to_csv_bytes(leads: List[Dict[str, Any]]) -> bytes:
    """Convert leads to CSV bytes for download."""
    csv_str = leads_to_csv(leads)
    return csv_str.encode("utf-8")
