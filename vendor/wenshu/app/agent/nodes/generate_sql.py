from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.prompts.prompt_loader import prompt_loader
import yaml
from app.core.log import logger

async def generate_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "生成SQL", "status": "running"})

    query = state["query"]
    table_infos = state["table_infos"]
    metric_infos = state["metric_infos"]
    date_info = state["date_info_state"]
    db_info = state["db_info_state"]

    prompt = PromptTemplate(template=prompt_loader("generate_sql"),
                            input_variables=["query", "table_infos", "metric_infos", "date_info",
                                             "db_info"])
    output_parser = StrOutputParser()

    chain = prompt | llm | output_parser

    result = await chain.ainvoke(
        {"query": query,
         "table_infos": yaml.dump(table_infos, allow_unicode=True, sort_keys=False),
         "metric_infos": yaml.dump(metric_infos, allow_unicode=True, sort_keys=False),
         "date_info": yaml.dump(date_info, allow_unicode=True, sort_keys=False),
         "db_info": yaml.dump(db_info, allow_unicode=True, sort_keys=False)
         })
    writer({"type": "progress", "step": "生成SQL", "status": "success"})
    logger.info(f"生成的SQL: {result}")
    return {"sql":result}
