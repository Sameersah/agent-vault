import sys
import os
from pathlib import Path

# Add the backend directory to the path
sys.path.append('/Users/sameer/Documents/hackathon/agentic-shopping/backend')

# Test the orchestrator agent file paths
from agents.orchestrator_agent import OrchestratorAgent

# Create orchestrator agent instance
agent = OrchestratorAgent()

print("FILES_DIR:", agent.FILES_DIR)
print("FILES_DIR exists:", agent.FILES_DIR.exists())
print("CONFIG_DIR:", agent.CONFIG_DIR)
print("CONFIG_DIR exists:", agent.CONFIG_DIR.exists())

# Test list_files method
files = agent.list_files()
print(f"Found {len(files)} files: {files}")

# Test read_file method
content = agent.read_file("config/app_config.json")
print(f"Read file result: {content}")
