
class AgentOrchestrator:
    """
    Central controller for the TUSDIO AI agent system.
    Registers agents and coordinates their execution.
    """

    def __init__(self):
        self.agents = {}

    def register_agent(self, agent_name, agent_function):

        if not callable(agent_function):
            raise TypeError("Agent must be a callable function.")

        self.agents[agent_name] = agent_function

    def list_agents(self):

        return list(self.agents.keys())

    def run_agent(self, agent_name, **kwargs):

        if agent_name not in self.agents:
            raise ValueError(
                f"Agent '{agent_name}' is not registered."
            )

        return self.agents[agent_name](**kwargs)
