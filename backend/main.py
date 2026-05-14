import os
import json
import re
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Medical Device Compliance Analysis API")

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure Seed Model (via OpenAI compatible client)
api_key = os.getenv("SEED_API_KEY")
base_url = os.getenv("SEED_BASE_URL", "https://api.byteplus.com/v1")
model_name = os.getenv("SEED_MODEL_NAME", "seed-2-0-lite-260228")

client = None
if api_key and api_key != "your_seed_api_key_here":
    client = AsyncOpenAI(api_key=api_key, base_url=base_url)

class AnalysisResponse(BaseModel):
    status: str
    report: dict

def read_data_files():
    # Paths relative to the script location
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # The files are in the parent directory of 'compliance-poc'
    data_dir = os.path.dirname(base_path)
    
    logs_path = os.path.join(data_dir, "medical_device_logs_1000.txt")
    constraints_path = os.path.join(data_dir, "Medical Device Regulatory Constraints.md")
    
    try:
        with open(logs_path, "r") as f:
            logs = f.read()
        with open(constraints_path, "r") as f:
            constraints = f.read()
        return logs, constraints
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=f"Required data files not found: {str(e)}")

def extract_json(text):
    # Try to find something that looks like a JSON object
    text = text.strip()
    
    # Handle markdown blocks
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
        
    # If it still doesn't look like JSON, try regex to find the first { and last }
    try:
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group())
    except Exception:
        pass
        
    # Final attempt: just try to parse the text as is
    return json.loads(text)

@app.get("/api/analyze")
async def analyze_compliance():
    if not client:
        raise HTTPException(status_code=400, detail="Seed API Key not configured in .env file")

    logs, constraints = read_data_files()

    prompt = f"""
    You are an expert Medical Device Regulatory Compliance Analyst.
    Analyze the following medical device logs against the provided regulatory constraints.
    
    REGULATORY CONSTRAINTS:
    {constraints}
    
    DEVICE LOGS:
    {logs}
    
    TASK:
    1. Identify all regulatory violations.
    2. Provide evidence for each violation (timestamp and log entry).
    3. Categorize severity (Critical, Major, Minor).
    4. Provide a root cause analysis for the most significant issues.
    5. Summarize the overall compliance status.
    
    OUTPUT FORMAT:
    Return ONLY a valid JSON object with the following structure:
    {{
        "overall_status": "Compliant" | "Non-Compliant" | "Critical Violations Detected",
        "summary": "Brief summary of findings",
        "violations": [
            {{
                "id": "REG-XXXX",
                "severity": "Critical" | "Major" | "Minor",
                "description": "Description of the violation",
                "evidence": ["Timestamp: Event"],
                "impact": "Regulatory impact"
            }}
        ],
        "root_cause_analysis": "Deep dive into why issues occurred",
        "recommendations": ["Step 1", "Step 2"]
    }}
    """

    try:
        response = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a regulatory compliance bot that outputs ONLY raw JSON."},
                {"role": "user", "content": prompt}
            ]
        )
        
        # Check if response is a string or an object
        if isinstance(response, str):
            content = response
        elif hasattr(response, 'choices'):
            content = response.choices[0].message.content
        elif isinstance(response, dict):
            content = response['choices'][0]['message']['content']
        else:
            content = str(response)

        try:
            report = extract_json(content)
            return {"status": "success", "report": report}
        except json.JSONDecodeError as je:
            print(f"JSON Parsing Error. Content was: {content}")
            raise HTTPException(status_code=500, detail=f"AI returned invalid JSON: {str(je)}. Check backend logs for raw output.")
            
    except Exception as e:
        print(f"Analysis Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Seed AI Analysis failed: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
