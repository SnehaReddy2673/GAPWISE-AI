from agents.exam_agent import ExamAgent
from agents.gap_agent import GapAgent
from agents.concept_agent import ConceptAgent
from agents.revision_agent import RevisionAgent
from agents.doubt_agent import DoubtAgent
from agents.strategy_agent import StrategyAgent

class Orchestrator:
    def __init__(self):
        self.agents={"exam":ExamAgent(),"gap":GapAgent(),"concept":ConceptAgent(),"revision":RevisionAgent(),"doubt":DoubtAgent(),"strategy":StrategyAgent()}
    def execute(self, agent_name, payload, learner):
        if agent_name not in self.agents:
            raise ValueError(f"Unknown agent: {agent_name}")
        result=self.agents[agent_name].run(payload,learner)
        return {"agent":self.agents[agent_name].name,"result":result}
