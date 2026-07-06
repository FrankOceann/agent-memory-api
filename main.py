from fastapi import FastAPI


app = FastAPI(title="Agent Memory API")

@app.get("/")
def read_root():
    return {"message": "Agent Memory API"}