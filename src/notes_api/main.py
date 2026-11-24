from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Notes API")


class Echo(BaseModel):
    text: str


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello from the notes API 2"}


@app.get("/hello/{name}")
def say_hello(name: str, shout: bool = False) -> dict[str, str]:
    message = f"Hello, {name}!"
    return {"message": message.upper() if shout else message}


@app.post("/echo", status_code=201)
def echo(payload: Echo) -> Echo:
    return payload


@app.get("/boom")
def boom() -> float:
    return 1 / 0
