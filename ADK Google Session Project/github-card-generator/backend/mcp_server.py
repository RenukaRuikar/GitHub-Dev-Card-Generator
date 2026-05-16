import os
import json
import httpx
from fastmcp import FastMCP
from google import genai
from google.genai import types
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

mcp = FastMCP("GitHub Card Tools")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

@mcp.tool()
async def scrape_github(username: str) -> dict:
    """Fetch profile and top 6 repo data for a GitHub user."""
    headers = {}
    github_token = os.getenv("GITHUB_TOKEN")
    if github_token:
        headers["Authorization"] = f"token {github_token}"
        
    async with httpx.AsyncClient(headers=headers) as http_client:
        # Fetch user info
        user_resp = await http_client.get(f"https://api.github.com/users/{username}")
        user_resp.raise_for_status()
        user_data = user_resp.json()

        # Fetch repos
        repos_resp = await http_client.get(f"https://api.github.com/users/{username}/repos?sort=updated&per_page=30")
        repos_resp.raise_for_status()
        repos_data = repos_resp.json()

    # Sort repos by stars and take top 6
    top_repos = sorted(repos_data, key=lambda x: x.get("stargazers_count", 0), reverse=True)[:6]
    
    # Simple language aggregation
    languages = {}
    for repo in repos_data:
        lang = repo.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1
    
    sorted_languages = sorted(languages.items(), key=lambda x: x[1], reverse=True)

    return {
        "name": user_data.get("name") or username,
        "bio": user_data.get("bio"),
        "location": user_data.get("location"),
        "avatar_url": user_data.get("avatar_url"),
        "public_repos": user_data.get("public_repos"),
        "followers": user_data.get("followers"),
        "top_repos": [
            {
                "name": r["name"],
                "stars": r["stargazers_count"],
                "language": r["language"],
                "description": r["description"]
            } for r in top_repos
        ],
        "most_used_languages": [lang for lang, count in sorted_languages[:5]]
    }

@mcp.tool()
async def analyze_profile(github_data: dict) -> dict:
    """Use Gemini to analyze a GitHub profile and return personality/theme details."""
    prompt = f"""
    Analyze this GitHub profile data:
    {json.dumps(github_data, indent=2)}

    Return a JSON object with:
    - developer_vibe (1 sentence personality)
    - top_skills (list of 3)
    - fun_fact (something clever inferred from their repos)
    - card_theme (one of: "hacker", "builder", "researcher", "designer", "open-source-hero")
    
    Only return valid JSON.
    """
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
        )
    )
    return json.loads(response.text)

@mcp.tool()
async def generate_card_html(username: str, github_data: dict, analysis: dict) -> str:
    """Generates a self-contained HTML string for a beautiful dev card."""
    theme = analysis.get("card_theme", "builder")
    
    theme_styles = {
        "hacker": "bg-black text-green-500 border-green-500 font-mono",
        "builder": "bg-gray-100 text-blue-900 border-blue-300",
        "researcher": "bg-indigo-900 text-white border-indigo-400",
        "designer": "bg-pink-50 text-pink-900 border-pink-300",
        "open-source-hero": "bg-orange-50 text-orange-900 border-orange-400"
    }
    
    style_class = theme_styles.get(theme, theme_styles["builder"])
    
    repos_html = "".join([
        f'<div class="p-2 border border-current border-opacity-30 rounded mb-2"><strong>{r["name"]}</strong> ({r["stars"]}⭐) <p class="text-xs">{r["language"]}</p></div>'
        for r in github_data["top_repos"][:3]
    ])
    
    skills_html = "".join([
        f'<span style="padding: 2px 8px; font-size: 0.75rem; font-weight: 700; border-radius: 4px; margin-right: 4px; border: 1px solid currentColor; display: inline-block;">{skill}</span>'
        for skill in analysis["top_skills"]
    ])
    
    languages_html = "".join([
        f'<span style="display: inline-block; border-radius: 9999px; padding: 2px 12px; font-size: 0.75rem; font-weight: 600; margin-right: 8px; margin-bottom: 8px; border: 1px solid currentColor;">{lang}</span>'
        for lang in github_data["most_used_languages"]
    ])

    html = f"""
    <div class="max-w-md p-6 rounded-xl border-4 shadow-2xl {style_class}">
        <div class="flex items-center mb-4">
            <img src="{github_data['avatar_url']}" class="w-16 h-16 rounded-full mr-4 border-2 border-current shadow-sm">
            <div>
                <h2 class="text-2xl font-bold">{github_data['name']}</h2>
                <p class="text-sm opacity-80">@{username}</p>
            </div>
        </div>
        <p class="italic mb-4 text-sm">"{analysis['developer_vibe']}"</p>
        
        <div class="mb-4">
            <h3 class="text-xs uppercase tracking-wider font-bold opacity-60 mb-2">Top Skills</h3>
            <div class="flex flex-wrap gap-y-2">{skills_html}</div>
        </div>

        <div class="grid grid-cols-2 gap-4 mb-4 text-center">
            <div class="p-2 border border-current border-opacity-30 rounded"><strong>{github_data['public_repos']}</strong><br/><span class="text-xs uppercase">Repos</span></div>
            <div class="p-2 border border-current border-opacity-30 rounded"><strong>{github_data['followers']}</strong><br/><span class="text-xs uppercase">Followers</span></div>
        </div>
        
        <h3 class="text-xs uppercase tracking-wider font-bold opacity-60 mb-2">Featured Repos</h3>
        <div class="space-y-1">{repos_html}</div>
        
        <div class="mt-4 pt-4 border-t border-current border-opacity-20 text-xs opacity-70 italic">
            <strong>Fun Fact:</strong> {analysis['fun_fact']}
        </div>
    </div>
    """
    return html

@mcp.tool()
async def save_card(username: str, html: str) -> str:
    """Saves the HTML to static/cards/{username}.html and returns the URL path."""
    static_dir = Path("static/cards")
    static_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = static_dir / f"{username}.html"
    file_path.write_text(html, encoding="utf-8")
    
    return f"/static/cards/{username}.html"

if __name__ == "__main__":
    mcp.run()
