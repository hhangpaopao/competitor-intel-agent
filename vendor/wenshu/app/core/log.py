"""vendor/wenshu 统一使用主项目 core/config.py 配置的 loguru logger。

融合前本模块自带一套 logger.remove()/patch/add()，与主项目 core/config.py 的
配置并存，形成两套日志系统：谁后 import 谁覆盖 sink/format，且 patch 出来的
logger 只在当前模块生效，其它模块从 loguru 直接 import 的 logger 没有
request_id 补丁 → format 引用 {extra[request_id]} 时抛 KeyError 刷屏。

现在统一：只做 re-export，不再调用 remove/add/patch。所有日志的格式、级别、
输出目标由主项目 core/config.py 单点控制（注入 session_id）。
独立运行 vendor/wenshu/main.py 时，本模块退化为 loguru 默认 logger，仍可用。
"""
from loguru import logger

__all__ = ["logger"]
