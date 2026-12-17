import base64
from app.core.config import settings
...
# Configuration
TIMEOUT = 30.0
...
    async with semaphore:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            prompt = f"Extract the following fields from this document image in JSON format: {target_fields}. Only return valid JSON."
            
            payload = {
                "model": settings.OLLAMA_MODEL,
                "prompt": prompt,
                "format": "json",
                "stream": False,
                "options": {
                    "temperature": 0.0
                },
                "images": [base64.b64encode(image_bytes).decode("utf-8")]
            }
            
            try:
                response = await client.post(f"{settings.OLLAMA_BASE_URL}/api/generate", json=payload)
                response.raise_for_status()
                data = response.json()
                
                if "response" in data:
                    result = json.loads(data["response"])
                    
                    # 2. Log Usage (Atomic deduction happens here by logging success)
                    await QuotaManager.log_usage(
                        session, 
                        tenant_id, 
                        settings.OLLAMA_MODEL, 
                        prompt, 
                        tokens_used=100  # Placeholder for actual token count
                    )
                    
                    return result
                else:
                    return {"error": "Unexpected response format from Ollama", "raw": data}
            ...


