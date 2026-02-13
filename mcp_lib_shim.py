
import sys
import json
import inspect
import asyncio
from typing import Callable, Any, Dict, List

class FastMCP:
    """
    A lightweight, standalone implementation of a Model Context Protocol (MCP) server
    that communicates via Stdio (JSON-RPC 2.0). 
    
    This is used because the official 'mcp' SDK requires Python 3.10+, 
    and we are running on Python 3.9.
    """
    def __init__(self, name: str):
        self.name = name
        self.tools: Dict[str, Callable] = {}

    def tool(self):
        """Decorator to register a function as a tool."""
        def decorator(func: Callable):
            self.tools[func.__name__] = func
            return func
        return decorator

    async def _handle_request(self, request: Dict[str, Any]):
        method = request.get("method")
        msg_id = request.get("id")
        
        if method == "tools/list":
            # Return list of tools
            tools_list = []
            for name, func in self.tools.items():
                sig = inspect.signature(func)
                doc = inspect.getdoc(func)
                
                # Simplified schema generation
                # We assume parameters are strings unless annotated otherwise.
                # In a real impl, we would use pydantic or strict typing introspection.
                
                schema = {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
                for param_name, param in sig.parameters.items():
                    schema["properties"][param_name] = {"type": "string", "description": "Parameter"} 
                    if param.default == inspect.Parameter.empty:
                        schema["required"].append(param_name)
                
                tools_list.append({
                    "name": name,
                    "description": doc or "",
                    "inputSchema": schema
                })
            
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "tools": tools_list
                }
            }

        elif method == "tools/call":
            # Execute tool
            params = request.get("params", {})
            tool_name = params.get("name")
            args = params.get("arguments", {})
            
            if tool_name in self.tools:
                try:
                    func = self.tools[tool_name]
                    if inspect.iscoroutinefunction(func):
                        result = await func(**args)
                    else:
                        result = func(**args)
                    
                    return {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "result": {
                            "content": [{"type": "text", "text": str(result)}]
                        }
                    }
                except Exception as e:
                    return {
                        "jsonrpc": "2.0",
                        "id": msg_id,
                        "error": {
                            "code": -32603,
                            "message": str(e)
                        }
                    }
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "error": {
                        "code": -32601,
                        "message": f"Tool {tool_name} not found"
                    }
                }
        
        # Initialize (Handshake)
        elif method == "initialize":
             return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": "2024-11-05", 
                    "serverInfo": {
                        "name": self.name,
                        "version": "0.1.0"
                    },
                    "capabilities": {
                        "tools": {}
                    }
                }
            }
        
        elif method == "notifications/initialized":
             # No response needed for notification
             return None

        else:
             # Unknown method or notification
            return None

    def run(self):
        """Runs the server loop over Stdio."""
        # Check if running interactively or piped
        if sys.stdin.isatty():
             print("MCP Server Running... (Pipe JSON-RPC to stdin)", file=sys.stderr)
        
        try:
             asyncio.run(self._run_async())
        except KeyboardInterrupt:
             pass

    async def _run_async(self):
        # Asynchronously read from stdin
        loop = asyncio.get_event_loop()
        reader = asyncio.StreamReader()
        protocol = asyncio.StreamReaderProtocol(reader)
        await loop.connect_read_pipe(lambda: protocol, sys.stdin)
        
        while True:
            line = await reader.readline()
            if not line:
                break
            try:
                msg = line.decode('utf-8').strip()
                if not msg: continue
                
                request = json.loads(msg)
                response = await self._handle_request(request)
                if response:
                    # Write response to stdout with newline
                    sys.stdout.write(json.dumps(response) + "\n")
                    sys.stdout.flush()
            except json.JSONDecodeError:
                continue
            except Exception as e:
                # Log to stderr
                sys.stderr.write(f"Error handling request: {e}\n")
                sys.stderr.flush()
