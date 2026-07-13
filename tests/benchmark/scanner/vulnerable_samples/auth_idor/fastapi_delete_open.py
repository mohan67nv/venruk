"""CC-AUTH-002 — FastAPI DELETE without Depends auth."""
from fastapi import FastAPI

app = FastAPI()


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    return {"deleted": item_id}
