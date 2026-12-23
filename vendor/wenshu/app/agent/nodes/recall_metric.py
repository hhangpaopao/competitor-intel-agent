from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime
from app.core.log import logger
from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.entities.metric_info import MetricInfo
from app.prompts.prompt_loader import prompt_loader


async  def recall_metric(state: DataAgentState,runtime: Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer("召回指标信息")
    keywords = state["keywords"]
    metric_qdrant_repository = runtime.context["metric_qdrant_repository"]
    embedding_client = runtime.context["embedding_client"]
    query = state["query"]

    # 借用llm扩宽keyword->结构化输出
    # chain = prompt | llm | output_parser
    prompt = PromptTemplate(template=prompt_loader("extend_keywords_for_metric_recall"), input_variables=['query'])
    output_parser = JsonOutputParser()
    chain = prompt | llm | output_parser

    result = await chain.ainvoke({"query": query})

    keywords = set(keywords + result)

    # 从qdrant召回
    # 从Qdrant中检索字段信息
    metric_info_map: dict[str, MetricInfo] = {}
    for keyword in keywords:
        # 对keyword进行Embedding
        embedding = await embedding_client.aembed_query(keyword)
        current_metric_infos: list[MetricInfo] = await metric_qdrant_repository.search(embedding)
        for metric_info in current_metric_infos:
            if metric_info.id not in metric_info_map:
                metric_info_map[metric_info.id] = metric_info
    retrieved_metric_infos: list[MetricInfo] = list(metric_info_map.values())
    logger.info(f"检索指标{retrieved_metric_infos}")
    return {"retrieved_metric_infos": retrieved_metric_infos}

