import requests
import json
import re
from utils.logger import get_logger

logger = get_logger()

def extract_employment_records_via_llm(text, model="qwen2.5:3b"):
    """
    Queries local Ollama instance to extract structured JSON employment records.
    Returns a list of dictionaries with employment records, or empty list on failure.
    """
    url = "http://localhost:11434/api/chat"
    
    prompt = f"""Extract all employment records from the following resume text.
For each record, return a JSON object with these fields:
- designation: designation/role
- organization: organization/institution/company name
- start_date: starting date
- end_date: ending date or "Present"
- employment_type: "Academic", "Research", "Industry", or "Administrative"

Your output must be JSON only, matching this schema:
[
  {{
    "designation": "...",
    "organization": "...",
    "start_date": "...",
    "end_date": "...",
    "employment_type": "..."
  }}
]
Do not include any explanation, markdown formatting, or HTML tags. Output raw JSON list only.

Resume Text:
{text}"""

    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "stream": False,
        "format": "json"
    }
    
    headers = {"Content-Type": "application/json"}
    
    try:
        logger.info(f"Querying local Ollama model '{model}' for employment records...")
        response = requests.post(url, json=payload, headers=headers, timeout=45)
        response.raise_for_status()
        
        result = response.json()
        content = result.get("message", {}).get("content", "").strip()
        
        if not content:
            logger.warning("Ollama returned empty response content.")
            return []
            
        # Clean markdown wrappers if any
        cleaned_content = re.sub(r"^```(?:json)?\s*", "", content)
        cleaned_content = re.sub(r"\s*```$", "", cleaned_content).strip()
        
        try:
            records = json.loads(cleaned_content)
            if isinstance(records, list):
                logger.info(f"Successfully extracted {len(records)} employment records from LLM.")
                return records
            elif isinstance(records, dict) and "records" in records:
                return records["records"]
            else:
                logger.warning(f"Extracted JSON was not a list: {type(records)}")
                return []
        except json.JSONDecodeError as jde:
            logger.error(f"Failed to parse LLM content as JSON: {jde}. Raw content: {content}")
            return []
            
    except requests.exceptions.RequestException as ree:
        logger.warning(f"Ollama request failed (is Ollama running?): {ree}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error in LLM extraction: {e}")
        return []
