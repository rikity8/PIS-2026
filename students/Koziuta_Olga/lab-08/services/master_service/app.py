from fastapi import FastAPI

app = FastAPI(title="Master Service")

masters_db = {
    "M-001": {"id": "M-001", "name": "Анна", "specialty": "стрижка"},
    "M-002": {"id": "M-002", "name": "Мария", "specialty": "маникюр"},
}


@app.get("/api/masters")
async def list_masters():
    return list(masters_db.values())


@app.get("/api/masters/{master_id}")
async def get_master(master_id: str):
    return masters_db.get(master_id, {"error": "not found"})


@app.get("/health")
async def health():
    return {"status": "healthy"}