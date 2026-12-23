import uuid
from urllib.request import Request

from fastapi import FastAPI

from app.api.routers.query_router import query_router
from app.api.schemas.lifespan import lifespan
from app.core.context import request_id_contextvar

app = FastAPI(lifespan= lifespan)
app.include_router(query_router)


@app.middleware("http")
async def add_process_time_header(request: Request,call_next):
    #请求被处理前
    requst_id=uuid.uuid4()
    request_id_contextvar.set(requst_id)
    response = await call_next(request)

    #请求被处理后
    return response
