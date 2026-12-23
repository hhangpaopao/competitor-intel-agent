from typing import Annotated

from fastapi import APIRouter, Depends
from starlette.responses import StreamingResponse

from app.api.schemas.dependencies import get_query_router
from app.api.schemas.query_schema import QuerySchema
from app.services.query_service import QueryService

query_router = APIRouter()



@query_router.post("/app/query")
async def query_handler(query:QuerySchema,query_service:Annotated[QueryService,Depends(get_query_router)]):
    return StreamingResponse(query_service.query(query.query),media_type="text/event-stream")
