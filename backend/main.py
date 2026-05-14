import os
import json
import re
import base64
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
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

class GraphAnalysisRequest(BaseModel):
    image_filename: str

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

@app.get("/api/image/{filename}")
async def get_image(filename: str):
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    image_path = os.path.join(base_path, "images", filename)
    if not os.path.exists(image_path):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(image_path)

@app.post("/api/analyze-graph")
async def analyze_graph(request: GraphAnalysisRequest):
    if not client:
        raise HTTPException(status_code=400, detail="Seed API Key not configured in .env file")

    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    image_path = os.path.join(base_path, "images", request.image_filename)

    if not os.path.exists(image_path):
        raise HTTPException(status_code=404, detail=f"Image not found at {image_path}")

    # 1. Encode image
    with open(image_path, "rb") as img_file:
        base64_image = base64.b64encode(img_file.read()).decode('utf-8')

    # 2. Extract Data from Graph
    extract_prompt = "You are a data extraction bot. Extract the time (in minutes) and temperature data points from this graph. Output ONLY a valid CSV format with two columns: 'time_minutes' and 'temperature_celsius'. Make sure to accurately read the x-axis as minutes. Do not add any markdown formatting or extra text."
    
    try:
        extract_response = await client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "user", 
                    "content": [
                        {"type": "text", "text": extract_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                    ]
                }
            ]
        )
        
        if isinstance(extract_response, str):
            csv_content = extract_response
        elif hasattr(extract_response, 'choices'):
            csv_content = extract_response.choices[0].message.content
        elif isinstance(extract_response, dict):
            csv_content = extract_response['choices'][0]['message']['content']
        else:
            csv_content = str(extract_response)
            
        csv_content = csv_content.strip()
        if csv_content.startswith("```csv"):
            csv_content = csv_content.split("```csv")[1].split("```")[0].strip()
        elif csv_content.startswith("```"):
            csv_content = csv_content.split("```")[1].split("```")[0].strip()

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract graph data: {str(e)}")

    # 3. Save locally
    temp_csv_path = os.path.join(base_path, "temp_graph_data.csv")
    with open(temp_csv_path, "w") as f:
        f.write(csv_content)

    # 4. Analyze Data
    _, constraints = read_data_files()

    analysis_prompt = f"""
    You are an expert Medical Device Regulatory Compliance Analyst.
    Analyze the following extracted time (in minutes) and temperature data against the provided regulatory constraints.
    
    REGULATORY CONSTRAINTS:
    {constraints}
    
    EXTRACTED GRAPH DATA (CSV):
    {csv_content}
    
    TASK:
    1. First, perform a complete chronological analysis of the curve: identify EXACTLY at what times (in minutes) the temperature exceeds 8°C or drops below 2°C, the peak/lowest temperature reached during that excursion, and the total duration (in minutes) of each excursion.
    2. Evaluate ONLY the temperature limits, excursions, and sampling intervals present in the data against the regulatory constraints. Remember the time values are in MINUTES.
    3. DO NOT flag violations for missing hardware sensors (like redundant sensors, battery, etc.) as this dataset only contains single-sensor time/temperature points.
    4. If ANY temperature excursion violates the temperature bounds (2-8°C) or the allowed excursion duration constraints, you MUST mark overall_status as "Non-Compliant" and detail the violation.
    5. Provide a simple compliance and statistical summary (min, max, average temperatures).
    
    OUTPUT FORMAT:
    Return ONLY a valid JSON object with the following structure:
    {{
        "overall_status": "Compliant" | "Non-Compliant" | "Critical Violations Detected",
        "summary": "Provide a complete chronological analysis of the graph first (explicitly listing all excursions, exact time ranges in minutes, and peak temperatures). Then provide the statistical summary (min, max, avg temp) and the final compliance conclusion.",
        "violations": [
            {{
                "id": "REG-XXXX",
                "severity": "Critical" | "Major" | "Minor",
                "description": "Description of the violation",
                "evidence": ["Time X to Y mins: Temp reached Z °C"],
                "impact": "Regulatory impact"
            }}
        ],
        "root_cause_analysis": "Explanation of the temperature deviations based on the curve",
        "recommendations": ["Step 1", "Step 2"]
    }}
    """

    try:
        analysis_response = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a regulatory compliance bot that outputs ONLY raw JSON."},
                {"role": "user", "content": analysis_prompt}
            ]
        )
        
        if isinstance(analysis_response, str):
            content = analysis_response
        elif hasattr(analysis_response, 'choices'):
            content = analysis_response.choices[0].message.content
        elif isinstance(analysis_response, dict):
            content = analysis_response['choices'][0]['message']['content']
        else:
            content = str(analysis_response)

        report = extract_json(content)
        
    except Exception as e:
        # ensure cleanup even on failure
        if os.path.exists(temp_csv_path):
            os.remove(temp_csv_path)
        raise HTTPException(status_code=500, detail=f"Failed to analyze extracted data: {str(e)}")

    # 5. Delete temporary file
    if os.path.exists(temp_csv_path):
        os.remove(temp_csv_path)

    return {"status": "success", "report": report}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
