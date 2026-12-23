from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from app.prompts.prompt_loader import prompt_loader
from langgraph.runtime import Runtime
from app.core.log import logger
from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.entities.value_info import ValueInfo


async  def recall_value(state: DataAgentState,runtime: Runtime[DataAgentContext]):

    value_es_repository = runtime.context["value_es_repository"]
    writer = runtime.stream_writer
    writer("召回字段值信息")
    keywords = state["keywords"]
    query = state["query"]

    # 借助LLM扩展关键词
    prompt = PromptTemplate(template=prompt_loader("extend_keywords_for_value_recall"), input_variables=['query'])
    output_parser = JsonOutputParser()
    chain = prompt | llm | output_parser

    result = await chain.ainvoke({"query": query})

    keywords = set(keywords + result)

    # 根据关键词召回字段取值
    value_infos_map: dict[str, ValueInfo] = {}
    for keyword in keywords:
        current_value_infos: list[ValueInfo] = await value_es_repository.search(keyword)
        #去重
        for current_value_info in current_value_infos:
            if current_value_info.id not in value_infos_map:
                value_infos_map[current_value_info.id] = current_value_info

    retrieved_value_infos: list[ValueInfo] = list(value_infos_map.values())
    logger.info(f"检索到字段取值: {list(value_infos_map.keys())}")
    return {"retrieved_value_infos": retrieved_value_infos}
