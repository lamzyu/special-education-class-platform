from classroom_contracts.agent import AgentRequest, AgentResponse
from classroom_contracts.models import StatisticsRow
from classroom_contracts.preparation import PreparationAgentRequest, PreparationAgentResponse
from classroom_contracts.teaching import StatisticsInput
from fastapi import FastAPI

from .service import AgentService
from .settings import Settings
from .tools.statistics import summarize


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()
    service = AgentService(config)
    app = FastAPI(title="Classroom Agent Gateway", version="1.0")

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "provider": config.agent_provider,
            "configured": config.configured,
            "preparation_provider": config.preparation_provider,
            "student_materials_configured": config.student_materials_configured,
            "preparation_domains": {
                domain: config.preparation_configured(domain)
                for domain in ("academic", "life_community", "communication", "reasoning", "arts")
            },
        }

    @app.post("/internal/v1/agent-runs", response_model=AgentResponse)
    async def agent_runs(request: AgentRequest):
        return await service.run(request)

    @app.post("/internal/v1/preparation-runs", response_model=PreparationAgentResponse)
    async def preparation_runs(request: PreparationAgentRequest):
        from .providers.preparation import run
        return await run(request, config)

    @app.post("/internal/v1/statistics", response_model=list[StatisticsRow])
    def statistics(body: StatisticsInput):
        return summarize(body.records)

    return app
