import os

from pydantic_ai import Agent

agent = Agent(os.getenv("MODEL", "anthropic:claude-sonnet-5-6"))

result = agent.run_sync('What is the capital of France?')

print(result.output)