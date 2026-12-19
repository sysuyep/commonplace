"""支持 python3 -m reading_synthesis.mcp_server 启动标准输入输出 MCP 服务。"""

from .server import run_stdio_mcp_server

if __name__ == "__main__":
    run_stdio_mcp_server()
