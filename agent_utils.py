
import subprocess
import json
import os
import sys
import threading
from typing import List, Dict, Any, Optional, Type
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, create_model, Field

class LocalMCPClient:
    """
    A client that manages a local MCP server subprocess and wraps its tools for LangChain.
    """
    def __init__(self, server_script: str):
        self.server_script = server_script
        self.process = None
        self._msg_id = 0
        self._stderr_thread = None
        self._lock = threading.Lock()

    def _read_stderr(self):
        """Thread worker to read and discard stderr from the server to prevent pipe filling."""
        if not self.process or not self.process.stderr:
            return
        
        for _ in iter(self.process.stderr.readline, ""):
            pass

    def start(self):
        """Starts the MCP server subprocess."""
        # Use the same python interpreter as the current process
        # Use -u for unbuffered binary stdout and stderr
        cmd = [sys.executable, "-u", self.server_script]
        self.process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1 # Line buffered
        )
        
        # Start stderr reader thread
        self._stderr_thread = threading.Thread(target=self._read_stderr, daemon=True)
        self._stderr_thread.start()

        # Initial handshake
        self._send({"jsonrpc": "2.0", "method": "initialize", "id": self._next_id()})
        resp = self._read_response()
        
        # Send initialized notification
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def stop(self):
        """Stops the subprocess."""
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process = None

    def _next_id(self) -> int:
        self._msg_id += 1
        return self._msg_id

    def _send(self, req: Dict[str, Any]):
        if not self.process:
            raise RuntimeError("Server not started")
        
        json_req = json.dumps(req)
        try:
            self.process.stdin.write(json_req + "\n")
            self.process.stdin.flush()
        except BrokenPipeError:
            raise RuntimeError("Server process died")

    def _read_response(self) -> Dict[str, Any]:
        if not self.process:
            raise RuntimeError("Server not started")
        
        while True:
            line = self.process.stdout.readline()
            if not line:
                # If stdout is closed, check stderr
                stderr_output = self.process.stderr.read() if self.process.stderr else ""
                raise RuntimeError(f"Server closed connection. Stderr: {stderr_output}")
            
            try:
                msg = json.loads(line)
                # Return if it's a result or error to a request
                if "result" in msg or "error" in msg:
                    return msg
                # If ID is missing, it might be a notification or log, skip implementation specific details
                # But for our shim, we mostly send valid JSON-RPC
            except json.JSONDecodeError:
                continue

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        print(f"\n🛠️ [Tool Call]: {name} with arguments: {json.dumps(arguments, indent=2, ensure_ascii=False)}")
        with self._lock:
            req_id = self._next_id()
            self._send({
                "jsonrpc": "2.0", 
                "method": "tools/call", 
                "id": req_id,
                "params": {
                    "name": name, 
                    "arguments": arguments
                }
            })
            resp = self._read_response()
            
            if "error" in resp:
                return f"Error executing tool {name}: {resp['error']['message']}"
            
            # Result content is usually a list of text/image
            # Our shim returns {"content": [{"type": "text", "text": "..."}]}
            result = resp.get("result", {})
            content = result.get("content", [])
            
            text_content = []
            for c in content:
                if c.get("type") == "text":
                    text_content.append(c.get("text", ""))
                    
            return "\n".join(text_content)

    def get_tools(self) -> List[StructuredTool]:
        """Fetches tools from the server and converts them to LangChain StructuredTool objects."""
        with self._lock:
            req_id = self._next_id()
            self._send({"jsonrpc": "2.0", "method": "tools/list", "id": req_id})
            resp = self._read_response()
        
        if "error" in resp:
            raise RuntimeError(f"Failed to list tools: {resp['error']}")
            
        mcp_tools = resp["result"]["tools"]
        lang_tools = []
        
        for t in mcp_tools:
            name = t["name"]
            description = t["description"]
            input_schema = t.get("inputSchema", {})
            properties = input_schema.get("properties", {})
            required = input_schema.get("required", [])
            
            # Dynamically create Pydantic model for args
            fields = {}
            for prop_name, prop_def in properties.items():
                # Simplified type mapping: assume string for now as per shim
                # In robust impl, check prop_def["type"]
                # Default is required unless specified otherwise
                
                if prop_name in required:
                    fields[prop_name] = (str, Field(description=prop_def.get("description", "")))
                else:
                    fields[prop_name] = (Optional[str], Field(default=None, description=prop_def.get("description", "")))
            
            if not fields:
                # If no fields, use empty model
                ArgsModel = create_model(f"{name}Args")
            else:
                ArgsModel = create_model(f"{name}Args", **fields)
            
            # Create the closure
            # Must capture 'name' and 'self' correctly
            def make_tool_func(tool_name):
                 def _func(**kwargs):
                     return self.call_tool(tool_name, kwargs)
                 return _func

            tool = StructuredTool.from_function(
                func=make_tool_func(name),
                name=name,
                description=description,
                args_schema=ArgsModel
            )
            lang_tools.append(tool)
            
        return lang_tools
