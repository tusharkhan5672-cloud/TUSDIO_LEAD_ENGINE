
import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


class AILeadScoringAgent:

    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY not found in .env")

        self.client = Groq(api_key=api_key)
        self.model = "openai/gpt-oss-120b"

    def score_lead(self, lead):

        prompt = f"""
You are an expert B2B sales intelligence analyst
working for TUSDIO, a branding and product design agency.

Analyse this business lead:

Business: {lead.get('company', '')}
Niche: {lead.get('niche', '')}
Website: {lead.get('website', '')}
Website Audit: {lead.get('audit', '')}
Social Profiles: {lead.get('social_profiles', '')}

Return ONLY valid JSON in this format:

{{
    "score": 75,
    "pain_point": "A concise, evidence-based potential business problem",
    "reason": "Why this lead received this score",
    "recommendation": "Suggested next action"
}}

Scoring:
80-100: High priority
60-79: Good potential
40-59: Medium potential
0-39: Low priority

Important:
- Do not invent business facts.
- If evidence is missing, say so.
- Score based on available information.
- Return a score between 0 and 100.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional B2B lead scoring analyst. Return valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )

            result = json.loads(
                response.choices[0].message.content
            )

            score = int(result.get("score", 0))
            result["score"] = max(0, min(100, score))

            return {
                "success": True,
                "result": result
            }

        except Exception as error:
            return {
                "success": False,
                "error": str(error)
            }
