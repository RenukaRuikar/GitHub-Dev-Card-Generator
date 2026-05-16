import os
import asyncio
from agent import github_card_agent

async def test():
    print("Testing agent...")
    try:
        # Try to find a way to run it
        print("Methods:", [m for m in dir(github_card_agent) if not m.startswith('_')])
        
        # In some versions of ADK, agents are callable
        if callable(github_card_agent):
            print("Agent is callable")
            # result = github_card_agent("Hello")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test())
