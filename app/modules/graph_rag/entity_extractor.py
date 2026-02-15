import json

import structlog

from app.shared.bedrock.llm_service import BedrockLLMService
from app.shared.bedrock.schemas import LLMRequest

logger = structlog.get_logger()

EXTRACTION_SYSTEM_PROMPT = """You are an entity and relationship extraction system.
Given a text, extract all notable entities (people, organizations, concepts, locations, technologies, events)
and the relationships between them.

Return your response as valid JSON with this exact structure:
{
  "entities": [
    {"name": "Entity Name", "type": "PERSON|ORGANIZATION|CONCEPT|LOCATION|TECHNOLOGY|EVENT|OTHER"}
  ],
  "relations": [
    {"source": "Source Entity Name", "target": "Target Entity Name", "relation_type": "RELATION_TYPE"}
  ]
}

Rules:
- Entity names should be normalized (proper capitalization, no abbreviations where possible)
- Relation types should be UPPERCASE_SNAKE_CASE (e.g., WORKS_FOR, LOCATED_IN, DEVELOPED_BY)
- Only extract clearly stated relationships, not inferred ones
- Return ONLY the JSON, no other text"""


class LLMEntityExtractor:
    def __init__(self, llm_service: BedrockLLMService) -> None:
        self.llm_service = llm_service

    async def extract(self, text: str) -> dict:
        """Extract entities and relations from text using LLM.

        Returns dict with 'entities' and 'relations' keys.
        """
        try:
            response = await self.llm_service.generate(
                LLMRequest(
                    prompt=f"Extract entities and relationships from this text:\n\n{text}",
                    system_prompt=EXTRACTION_SYSTEM_PROMPT,
                    max_tokens=4096,
                    temperature=0.0,
                )
            )

            # Parse LLM JSON response
            result = self._parse_response(response.text)
            logger.info(
                "entities_extracted",
                entity_count=len(result.get("entities", [])),
                relation_count=len(result.get("relations", [])),
            )
            return result

        except Exception as e:
            logger.error("entity_extraction_failed", error=str(e))
            return {"entities": [], "relations": []}

    def _parse_response(self, text: str) -> dict:
        """Parse the LLM response, handling potential formatting issues."""
        # Try to find JSON in the response
        text = text.strip()

        # Handle markdown code blocks
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        try:
            result = json.loads(text)
        except json.JSONDecodeError:
            # Try to extract JSON from the text
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    result = json.loads(text[start:end])
                except json.JSONDecodeError:
                    logger.warning("entity_extraction_json_parse_failed", text=text[:200])
                    return {"entities": [], "relations": []}
            else:
                return {"entities": [], "relations": []}

        # Validate structure
        if "entities" not in result:
            result["entities"] = []
        if "relations" not in result:
            result["relations"] = []

        return result
