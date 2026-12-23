from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger


async  def validate_sql(state: DataAgentState,runtime: Runtime[DataAgentContext]):
    writer=runtime.stream_writer
    writer("校验sql")
    sql=state["sql"]
    try:
        dw_mysql_repository = runtime.context["dw_mysql_repository"]
        await dw_mysql_repository.validate(sql)
        logger.info("校验成功")
        return {
            "error": None,
        }
    except Exception as e:
        logger.error(str(e))
        return {
            "error": str(e)
        }



