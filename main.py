import os
import sys
import argparse
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

from agent_graph import build_graph
from agent_utils import LocalMCPClient
from langchain_core.messages import HumanMessage

def main():
    parser = argparse.ArgumentParser(description="Wolf of Wall Street Agent")
    parser.add_argument("--no-review", action="store_true", help="Disable Supervisor review after ReportWriter (Direct mode)")
    args = parser.parse_args()
    
    review_mode = not args.no_review
    
    # Ensure we have either a local endpoint or an API key
    if not os.getenv("OPENAI_API_KEY") and not os.getenv("OPENAI_BASE_URL"):
        print("Error: Neither OPENAI_API_KEY nor OPENAI_BASE_URL found. Please set at least one in .env or environment.")
        sys.exit(1)

    # 1. Start the MCP Server
    # We assume mcp_server.py is in the same directory
    server_script = os.path.join(os.path.dirname(__file__), "mcp_server.py")
    client = LocalMCPClient(server_script)
    
    print("Starting Wolf of Wall Street Agent...")
    if not review_mode:
        print("🚀 DIRECT MODE: Graph will end immediately after report generation.")
    
    try:
        client.start()
        print("MCP Server connected and initialized.")
        
        # 2. Build the Graph
        print("Building Agent Graph...")
        graph = build_graph(client, review_mode=review_mode)
        print("Graph built successfully.")
        
        # 3. Interactive Loop
        print("\n--- The Wolf is Ready ---")
        print("Enter a stock ticker to analyze (e.g., 'AAPL', 'NVDA') or 'q' to quit.")
        
        while True:
            user_input = input("\nUser: ").strip()
            if user_input.lower() in ["q", "quit", "exit"]:
                break
            
            if not user_input:
                continue
            
            # Construct the initial state
            initial_state = {
                "messages": [HumanMessage(content=f"Analyze {user_input} and give me a full report in chinese.")],
                "tasks": []
            }
            
            print("\n" + "="*60)
            print(f"🚀 PROCESSING REQUEST: {user_input}")
            print("="*60)
            
            start_request_time = time.time()
            lasft_request_time = start_request_time
            
            # Run the graph
            # We stream the output to see progress
            for event in graph.stream(initial_state):
                # The LLM streams its output directly via callbacks
                print("\n" + "="*60)
                print(event)
                print("\n" + "="*60)
                print(f"Time: {time.time() - lasft_request_time:.2f}s")
                lasft_request_time = time.time()
            
            total_duration = time.time() - start_request_time
            print("\n" + "-"*60)
            print(f"✅ REPORT COMPLETE | Ticker: {user_input} | Time: {total_duration:.2f}s")
            print("-"*60)

    except Exception as e:
        print(f"\nCritical Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nStopping MCP Server...")
        client.stop()
        print("Goodbye.")

if __name__ == "__main__":
    main()
