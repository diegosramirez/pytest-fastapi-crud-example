from app import models, user
from app.tags import routes as tags
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

origins = [
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(user.router, tags=["Users"], prefix="/api/users")
app.include_router(tags.router, tags=["Tags"], prefix="/api/tags")


@app.get("/api/healthchecker")
def root():
    return {"message": "The API is LIVE!!"}
