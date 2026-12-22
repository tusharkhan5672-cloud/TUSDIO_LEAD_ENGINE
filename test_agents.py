
from agents.orchestrator import AgentOrchestrator
from agents.website_agent import WebsiteIntelligenceAgent


# Create orchestrator
orchestrator = AgentOrchestrator()

# Create website agent
website_agent = WebsiteIntelligenceAgent()

# Register website agent
orchestrator.register_agent(
    "website",
    website_agent.run
)

# Display registered agents
print("Registered agents:")
print(orchestrator.list_agents())

# Test website agent
result = orchestrator.run_agent(
    "website",
    website_url="https://example.com"
)

print("\nWebsite Agent Result:")
print(result)
