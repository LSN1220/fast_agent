from fastapi import FastAPI

from fast_agent.api.routes import knowledge, runs, workflows


def create_app() -> FastAPI:
    app = FastAPI(title="Fast Agent", version="0.1.0")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(workflows.router)
    app.include_router(runs.router)
    app.include_router(knowledge.router)
    return app


app = create_app()
