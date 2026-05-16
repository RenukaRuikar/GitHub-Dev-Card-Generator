import asyncio
import os
import json
from mcp import ClientSession, StdioServerParameters, stdio_client
from dotenv import load_dotenv

load_dotenv()

async def main():
    # Configure the server parameters
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"],
        env=os.environ.copy()
    )

    print("--- Connecting to MCP Server ---")
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                username = "torvalds"
                
                # 1. Scrape GitHub
                print(f"1. Scraping GitHub for '{username}'...")
                scrape_result = await session.call_tool("scrape_github", {"username": username})
                if scrape_result.isError:
                    print(f"FAILED at scrape_github: {scrape_result.content}")
                    return
                
                github_data_str = scrape_result.content[0].text
                github_dict = json.loads(github_data_str)

                # 2. Analyze Profile
                print("2. Analyzing profile using Gemini...")
                analysis_result = await session.call_tool("analyze_profile", {"github_data": github_dict})
                if analysis_result.isError:
                    print(f"FAILED at analyze_profile: {analysis_result.content}")
                    return
                
                analysis_data_str = analysis_result.content[0].text
                analysis_dict = json.loads(analysis_data_str)

                # 3. Generate HTML
                print("3. Generating HTML card...")
                html_result = await session.call_tool("generate_card_html", {
                    "username": username,
                    "github_data": github_dict,
                    "analysis": analysis_dict
                })
                if html_result.isError:
                    print(f"FAILED at generate_card_html: {html_result.content}")
                    return
                
                html_content = html_result.content[0].text

                # 4. Print results
                print("\n--- TEST RESULTS ---")
                print(f"Username: {username}")
                print(f"Card Theme: {analysis_dict.get('card_theme')}")
                print(f"Developer Vibe: {analysis_dict.get('developer_vibe')}")
                print("--------------------\n")
                print(f"HTML Card generated successfully (length: {len(html_content)})")

    except Exception as e:
        print(f"System Error during test: {e}")

if __name__ == "__main__":
    asyncio.run(main())
