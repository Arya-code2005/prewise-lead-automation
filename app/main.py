from fastapi import FastAPI

app = FastAPI(title="Prewise Lead Automation")


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "prewise-lead-automation", "status": "ready"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "prewise-lead-automation"}
