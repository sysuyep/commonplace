"""模型上下文协议（MCP）服务导出。"""

from .server import ReadingSynthesisMCPServer, TOOLS_SPEC, run_stdio_mcp_server

__all__ = ["ReadingSynthesisMCPServer", "TOOLS_SPEC", "run_stdio_mcp_server"]
