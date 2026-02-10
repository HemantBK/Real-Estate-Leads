import json
from typing import Dict, Any, Optional
from openai import OpenAI
from config import settings
from models import RealEstateLead, IntentSignal, UrgencyLevel
from utils.helpers import truncate_text
from utils.logger import get_logger

logger = get_logger("ai_enrichment")

SYSTEM_PROMPT = """You are an expert real estate lead analyst. Given a property listing or real estate posting, analyze it and return a JSON object with these fields:

1. "intent_signal": One of: fsbo, pre_foreclosure, price_reduced, motivated_seller, relocating, first_time_buyer, investor, downsizing, upgrading, expired_listing, general
2. "urgency": One of: high, medium, low
3. "urgency_score": Integer 0-100 (100 = most urgent)
4. "quality_score": Integer 0-100 (100 = highest quality lead for a real estate professional)
5. "timeline": Estimated transaction timeline (e.g., "Within 30 days", "1-3 months", "3-6 months", "Exploring options")
6. "property_type": One of: single_family, condo, townhouse, multi_family, land, commercial, unknown
7. "ai_summary": One sentence explaining why this is a good or bad lead

HIGH urgency signals:
- "Must sell", "motivated seller", "price reduced", "make offer", "below market"
- Pre-foreclosure, tax lien, or foreclosure mentions
- Relocation or job transfer mentions
- "Cash buyer", "pre-approved", "ready to close"
- FSBO with direct contact info
- Divorce, estate sale, or probate mentions

LOW urgency signals:
- "Just looking", "exploring options"
- No timeline mentioned
- Agent-represented standard listings
- Rental inquiries

Return ONLY valid JSON, nothing else."""


class AIEnrichmentService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    def enrich_lead(self, lead: RealEstateLead) -> RealEstateLead:
        """Use OpenAI to classify intent and score the lead."""
        text = lead.raw_listing_text or lead.description or ""
        if not text.strip():
            return lead

        listing_context = (
            f"Lead Type: {lead.lead_type.value}\n"
            f"Title/Name: {lead.name or 'N/A'}\n"
            f"Price: {lead.listing_price or 'Not listed'}\n"
            f"Location: {lead.property_address or 'N/A'}, "
            f"{lead.city or ''} {lead.state or ''}\n"
            f"Listing Text: {truncate_text(text, 800)}"
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": listing_context},
                ],
                temperature=0.3,
                max_tokens=300,
            )

            content = response.choices[0].message.content.strip()
            # Handle markdown code blocks
            if content.startswith("```"):
                content = content.split("\n", 1)[-1].rsplit("```", 1)[0]

            ai_data = json.loads(content)
            return self._apply_ai_data(lead, ai_data)

        except json.JSONDecodeError as e:
            logger.warning(f"AI returned invalid JSON: {e}")
            return lead
        except Exception as e:
            logger.error(f"AI enrichment error: {e}")
            return lead

    def _apply_ai_data(
        self, lead: RealEstateLead, ai_data: Dict[str, Any]
    ) -> RealEstateLead:
        """Apply AI classification data to lead."""
        # Intent signal
        intent_str = ai_data.get("intent_signal", "general")
        try:
            lead.intent_signal = IntentSignal(intent_str)
        except ValueError:
            lead.intent_signal = IntentSignal.GENERAL

        # Urgency
        urgency_str = ai_data.get("urgency", "medium")
        try:
            lead.urgency = UrgencyLevel(urgency_str)
        except ValueError:
            lead.urgency = UrgencyLevel.MEDIUM

        # Scores
        lead.urgency_score = max(0, min(100, int(ai_data.get("urgency_score", 50))))
        lead.quality_score = max(0, min(100, int(ai_data.get("quality_score", 50))))

        # Timeline
        lead.timeline = ai_data.get("timeline")

        # AI summary
        lead.ai_summary = ai_data.get("ai_summary")

        # Property type override from AI if more specific
        pt = ai_data.get("property_type")
        if pt and pt != "unknown":
            from models import PropertyType
            try:
                lead.property_type = PropertyType(pt)
            except ValueError:
                pass

        return lead

    def enrich_leads_batch(self, leads: list[RealEstateLead]) -> list[RealEstateLead]:
        """Enrich a list of leads sequentially."""
        enriched = []
        for i, lead in enumerate(leads):
            logger.info(f"Enriching lead {i+1}/{len(leads)}: {lead.name or lead.lead_id}")
            enriched_lead = self.enrich_lead(lead)
            enriched.append(enriched_lead)
        return enriched


# Singleton
ai_service = AIEnrichmentService()
