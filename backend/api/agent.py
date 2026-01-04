import os
import json
import uuid
from pathlib import Path
from typing import AsyncGenerator
from dotenv import load_dotenv
from google import genai
from google.genai import types

from backend.mcp.client import get_global_client

load_dotenv()


# Conversation history storage
class ConversationManager:
    def __init__(self):
        self._conversations: dict[str, list] = {}
    
    def create_conversation(self) -> str:
        """Create a new conversation and return its ID."""
        conv_id = str(uuid.uuid4())
        self._conversations[conv_id] = []
        return conv_id
    
    def get_history(self, conv_id: str) -> list:
        """Get conversation history."""
        return self._conversations.get(conv_id, [])
    
    def add_message(self, conv_id: str, role: str, content: str):
        """Add a message to conversation history."""
        if conv_id not in self._conversations:
            self._conversations[conv_id] = []
        self._conversations[conv_id].append({"role": role, "content": content})
    
    def clear_conversation(self, conv_id: str):
        """Clear a conversation's history."""
        if conv_id in self._conversations:
            self._conversations[conv_id] = []
    
    def delete_conversation(self, conv_id: str):
        """Delete a conversation."""
        self._conversations.pop(conv_id, None)


# Global conversation manager
conversations = ConversationManager()

# Load system prompt from AGENT.MD
AGENT_MD_PATH = Path(__file__).parent.parent.parent / "AGENT.MD"
SYSTEM_PROMPT = AGENT_MD_PATH.read_text() if AGENT_MD_PATH.exists() else ""

# Initialize Gemini client
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
MODEL = "models/gemini-3-flash-preview"


def mcp_to_gemini_tools(mcp_tools: list[dict]) -> list[types.Tool]:
    """Convert MCP tool schemas to Gemini function declarations."""
    function_declarations = []
    
    for tool in mcp_tools:
        input_schema = tool.get("input_schema", {})
        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])
        
        # Convert properties to Gemini schema format
        gemini_properties = {}
        for prop_name, prop_schema in properties.items():
            prop_type = prop_schema.get("type", "string")
            gemini_properties[prop_name] = types.Schema(
                type=_map_type(prop_type),
                description=prop_schema.get("description", ""),
            )
        
        # Create function declaration
        if gemini_properties:
            parameters = types.Schema(
                type=types.Type.OBJECT,
                properties=gemini_properties,
                required=required,
            )
        else:
            parameters = None
        
        func_decl = types.FunctionDeclaration(
            name=tool["name"],
            description=tool["description"],
            parameters=parameters,
        )
        function_declarations.append(func_decl)
    
    return [types.Tool(function_declarations=function_declarations)]


def _map_type(json_type: str) -> types.Type:
    """Map JSON schema types to Gemini types."""
    type_map = {
        "string": types.Type.STRING,
        "integer": types.Type.INTEGER,
        "number": types.Type.NUMBER,
        "boolean": types.Type.BOOLEAN,
        "array": types.Type.ARRAY,
        "object": types.Type.OBJECT,
    }
    return type_map.get(json_type, types.Type.STRING)


async def run_agent(message: str, conversation_id: str = None) -> dict:
    """
    Run the Gemini agent with MCP tools.
    
    Args:
        message: The user's message
        conversation_id: Optional conversation ID for multi-turn chat
    
    Returns:
        dict with 'response', 'functions_called', and 'conversation_id'
    """
    mcp_client = await get_global_client()
    
    # Get tools from MCP server
    mcp_tools = await mcp_client.list_tools()
    gemini_tools = mcp_to_gemini_tools(mcp_tools)
    
    # Track function calls
    functions_called = []
    
    # Handle conversation history
    if conversation_id is None:
        conversation_id = conversations.create_conversation()
    
    # Build contents from history + new message
    contents = []
    history = conversations.get_history(conversation_id)
    
    # Add conversation history
    for msg in history:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))
    
    if history:
        history_topics = []
        for msg in history:
            if msg["role"] == "user" and len(msg["content"]) > 50:
                preview = msg["content"][:200].replace("\n", " ")
                history_topics.append(preview)
        
        history_preview = "\n".join(history_topics[:3]) if history_topics else "Previous conversation context"
        
        reminder = f"""\n\n[CRITICAL INSTRUCTION - READ THIS FIRST]

The user has provided information in previous messages. Here's what they shared:
{history_preview}

BEFORE using any tools, you MUST:
1. Read ALL the conversation history above carefully
2. Check if the user's current question ("{message[:100]}...") can be answered using information they ALREADY provided
3. If yes, use that information directly - DO NOT search the database
4. Only use tools if the user is asking for ADDITIONAL information beyond what they've already shared

The user is asking about: "{message}"
Look in the conversation history above to see if they've already provided relevant information about this topic.

If they have, answer using their provided information. If not, then you may use tools.
]\n\n"""
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=reminder + message)]))
    else:
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))
    
    # Agent loop
    while True:
        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=gemini_tools,
            ),
        )
        
        # Check if we have a response
        if not response.candidates:
            return {"response": "No response generated", "functions_called": functions_called, "conversation_id": conversation_id}
        
        candidate = response.candidates[0]
        
        # Check if content exists
        if not candidate.content or not candidate.content.parts:
            return {"response": "No content generated", "functions_called": functions_called, "conversation_id": conversation_id}
        
        # Collect all parts from the response
        function_calls = []
        text_parts = []
        
        for part in candidate.content.parts:
            if part.function_call:
                function_calls.append(part.function_call)
            elif part.text:
                text_parts.append(part.text)
        
        # If no function calls, we have the final answer
        if function_calls == []:
            final_text = "".join(text_parts)
            conversations.add_message(conversation_id, "user", message)
            conversations.add_message(conversation_id, "assistant", final_text)
            return {
                "response": final_text,
                "functions_called": functions_called,
                "conversation_id": conversation_id,
            }
        
        # Add assistant response to contents
        contents.append(candidate.content)
        
        # Execute all function calls
        function_response_parts = []
        for fc in function_calls:
            tool_name = fc.name
            tool_args = dict(fc.args) if fc.args else {}
            
            functions_called.append(tool_name)
            
            # Call MCP tool
            try:
                result = await mcp_client.call_tool(tool_name, tool_args)
                result_str = json.dumps(result, default=str)
            except Exception as e:
                result_str = json.dumps({"error": str(e)})
            
            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_name,
                    response={"result": result_str},
                )
            )
        
        # Add function responses to contents
        contents.append(
            types.Content(role="user", parts=function_response_parts)
        )


async def run_agent_stream(message: str, conversation_id: str = None) -> AsyncGenerator[dict, None]:
    """
    Run the Gemini agent with streaming.
    
    Args:
        message: The user's message
        conversation_id: Optional conversation ID for multi-turn chat
    
    Yields dicts with either:
        - {"type": "tool_call", "name": str, "args": dict}
        - {"type": "tool_result", "name": str, "result": any}
        - {"type": "text", "content": str}
        - {"type": "done", "functions_called": list, "conversation_id": str}
        - {"type": "error", "message": str, "error_type": str}
    """
    try:
        mcp_client = await get_global_client()
        
        # Get tools from MCP server
        mcp_tools = await mcp_client.list_tools()
        gemini_tools = mcp_to_gemini_tools(mcp_tools)
        
        # Handle conversation history
        if conversation_id is None:
            conversation_id = conversations.create_conversation()
        
        # Build contents from history + new message
        contents = []
        history = conversations.get_history(conversation_id)
        
        # Add conversation history
        for msg in history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))
        
        # Add current message with reminder to check history if it exists
        if history:
            # Extract key topics from history to make reminder more specific
            history_topics = []
            for msg in history:
                if msg["role"] == "user" and len(msg["content"]) > 50:
                    # Get first 200 chars of user messages as context
                    preview = msg["content"][:200].replace("\n", " ")
                    history_topics.append(preview)
            
            history_preview = "\n".join(history_topics[:3]) if history_topics else "Previous conversation context"
            
            reminder = f"""\n\n[CRITICAL INSTRUCTION - READ THIS FIRST]

The user has provided information in previous messages. Here's what they shared:
{history_preview}

BEFORE using any tools, you MUST:
1. Read ALL the conversation history above carefully
2. Check if the user's current question ("{message[:100]}...") can be answered using information they ALREADY provided
3. If yes, use that information directly - DO NOT search the database
4. Only use tools if the user is asking for ADDITIONAL information beyond what they've already shared

The user is asking about: "{message}"
Look in the conversation history above to see if they've already provided relevant information about this topic.

If they have, answer using their provided information. If not, then you may use tools.
]\n\n"""
            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=reminder + message)]))
        else:
            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))
        
        functions_called = []
        
        while True:
            try:
                # Use streaming for text generation
                response_stream = client.models.generate_content_stream(
                    model=MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        tools=gemini_tools,
                    ),
                )
                
                # Collect the full response while streaming text
                all_parts = []
                function_calls = []
                collected_text_parts = []
                
                for chunk in response_stream:
                    if not chunk.candidates:
                        continue
                    
                    if not chunk.candidates[0].content or not chunk.candidates[0].content.parts:
                        continue
                        
                    for part in chunk.candidates[0].content.parts:
                        all_parts.append(part)
                        
                        if part.function_call:
                            function_calls.append(part.function_call)
                            yield {
                                "type": "tool_call",
                                "name": part.function_call.name,
                                "args": dict(part.function_call.args) if part.function_call.args else {},
                            }
                        elif part.text:
                            collected_text_parts.append(part.text)
                            yield {"type": "text", "content": part.text}
                
                # If no function calls, we're done
                if not function_calls:
                    final_text = "".join(collected_text_parts)
                    # Save to conversation history
                    conversations.add_message(conversation_id, "user", message)
                    conversations.add_message(conversation_id, "assistant", final_text)
                    yield {"type": "done", "functions_called": functions_called, "conversation_id": conversation_id}
                    return
                
                # Add assistant response to contents
                contents.append(types.Content(role="model", parts=all_parts))
                
                # Execute function calls
                function_response_parts = []
                for fc in function_calls:
                    tool_name = fc.name
                    tool_args = dict(fc.args) if fc.args else {}
                    
                    functions_called.append(tool_name)
                    
                    try:
                        result = await mcp_client.call_tool(tool_name, tool_args)
                        result_str = json.dumps(result, default=str)
                    except Exception as e:
                        result_str = json.dumps({"error": str(e)})
                    
                    yield {
                        "type": "tool_result",
                        "name": tool_name,
                        "result": result_str,
                    }
                    
                    function_response_parts.append(
                        types.Part.from_function_response(
                            name=tool_name,
                            response={"result": result_str},
                        )
                    )
                
                contents.append(types.Content(role="user", parts=function_response_parts))
                
            except Exception as e:
                error_str = str(e)
                
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
                    retry_msg = ""
                    if "retry" in error_str.lower():
                        import re
                        match = re.search(r'retry in (\d+)', error_str.lower())
                        if match:
                            retry_msg = f" Please wait {match.group(1)} seconds and try again."
                    
                    yield {
                        "type": "error",
                        "error_type": "rate_limit",
                        "message": f"API rate limit exceeded. You've hit the free tier limit of 20 requests/day for Gemini 2.5 Flash.{retry_msg}",
                    }
                else:
                    yield {
                        "type": "error",
                        "error_type": "api_error",
                        "message": f"API error: {error_str[:500]}",
                    }
                return
                
    except Exception as e:
        yield {
            "type": "error",
            "error_type": "connection_error",
            "message": f"Failed to connect to services: {str(e)[:200]}",
        }
        return
