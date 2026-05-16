import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from agent import github_card_agent

app = FastAPI(title="GitHub Dev Card Generator API")

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to your frontend URL
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure static directories exist
os.makedirs("static/cards", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

class CardRequest(BaseModel):
    username: str

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/")
def read_root():
    return {"message": "GitHub Dev Card Generator API is running"}

@app.post("/generate")
async def generate(request: CardRequest):
    try:
        # We'll use the MCP tools directly for reliable orchestration
        # in the sequence requested by the system instructions.
        from mcp_server import scrape_github, analyze_profile, generate_card_html, save_card
        
        print(f"Starting generation for {request.username}...")
        
        # 1. Scrape
        github_data = await scrape_github(request.username)
        
        # 2. Analyze
        analysis = await analyze_profile(github_data)
        
        # 3. Generate HTML
        html_content = await generate_card_html(request.username, github_data, analysis)
        
        # 4. Save
        card_url = await save_card(request.username, html_content)
        
        return {
            "url": card_url,
            "html": html_content
        }
    except Exception as e:
        print(f"Error generating card: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
