import asyncio
import os
from pathlib import Path
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import json


class MCPClient:
    """MCP Client that connects to the testimony search server via subprocess."""
    
    def __init__(self):
        self.session: ClientSession | None = None
        self._client_context = None
        self._session_context = None
        self._tools_cache: list[dict] | None = None
    
    async def connect(self):
        """Connect to MCP server by spawning server.py as subprocess."""
        server_path = Path(__file__).parent / "server.py"
        project_root = Path(__file__).parent.parent.parent
        
        # Set PYTHONPATH so subprocess can find 'backend' module
        env = os.environ.copy()
        env["PYTHONPATH"] = str(project_root)
        
        server_params = StdioServerParameters(
            command="python",
            args=[str(server_path)],
            env=env,
        )
        
        # Create stdio client connection
        self._client_context = stdio_client(server_params)
        read, write = await self._client_context.__aenter__()
        
        # Create session
        self._session_context = ClientSession(read, write)
        self.session = await self._session_context.__aenter__()
        
        # Initialize the session
        await self.session.initialize()
        
        return self
    
    async def disconnect(self):
        """Disconnect from MCP server and cleanup."""
        if self._session_context:
            await self._session_context.__aexit__(None, None, None)
        if self._client_context:
            await self._client_context.__aexit__(None, None, None)
        self.session = None
        self._tools_cache = None
    
    async def list_tools(self) -> list[dict]:
        """Get all available tools from the MCP server."""
        if not self.session:
            raise RuntimeError("Client not connected. Call connect() first.")
        
        if self._tools_cache is not None:
            return self._tools_cache
        
        result = await self.session.list_tools()
        
        # Convert to list of dicts with schema info
        self._tools_cache = [
            {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": tool.inputSchema if hasattr(tool, 'inputSchema') else {}
            }
            for tool in result.tools
        ]
        
        return self._tools_cache
    
    async def call_tool(self, name: str, arguments: dict) -> dict:
        """Execute a tool on the MCP server and return the result."""
        if not self.session:
            raise RuntimeError("Client not connected. Call connect() first.")
        
        result = await self.session.call_tool(name, arguments)
        
        # Extract content from result
        if result.content:
            # MCP returns content as a list of content blocks
            content = result.content[0]
            if hasattr(content, 'text'):
                # Try to parse as JSON, otherwise return as string
                try:
                    return json.loads(content.text)
                except json.JSONDecodeError:
                    return {"result": content.text}
            return {"result": str(content)}
        
        return {"result": None}


@asynccontextmanager
async def get_mcp_client():
    """Async context manager for MCP client."""
    client = MCPClient()
    try:
        await client.connect()
        yield client
    finally:
        await client.disconnect()


# Global client instance for reuse
_global_client: MCPClient | None = None


async def get_global_client() -> MCPClient:
    """Get or create global MCP client instance."""
    global _global_client
    if _global_client is None or _global_client.session is None:
        _global_client = MCPClient()
        await _global_client.connect()
    return _global_client


async def shutdown_global_client():
    """Shutdown the global client."""
    global _global_client
    if _global_client:
        await _global_client.disconnect()
        _global_client = None

