import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.api.agent import run_agent, run_agent_stream, conversations
from backend.mcp.client import get_global_client, shutdown_global_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage MCP client lifecycle."""
    # Startup: connect MCP client
    await get_global_client()
    print("MCP client connected")
    
    yield
    
    # Shutdown: disconnect MCP client
    await shutdown_global_client()
    print("MCP client disconnected")


app = FastAPI(title="Testimony Search", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    functions_called: list[str]
    conversation_id: str


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a message to the Gemini agent with MCP tools.
    
    The agent will:
    1. Analyze your question
    2. Call appropriate tools (semantic search, get hearing, etc.)
    3. Synthesize results into a response with citations
    
    Pass conversation_id to continue an existing conversation.
    """
    result = await run_agent(request.message, request.conversation_id)
    return ChatResponse(
        response=result["response"],
        functions_called=result["functions_called"],
        conversation_id=result["conversation_id"]
    )


@app.get("/chat/stream")
async def chat_stream(
    message: str = Query(..., description="The message to send to the agent"),
    conversation_id: str | None = Query(None, description="Optional conversation ID for multi-turn chat")
):
    """
    Stream a conversation with the Gemini agent.
    
    Returns Server-Sent Events (SSE) with the following event types:
    - tool_call: Agent is calling a tool
    - tool_result: Tool returned a result
    - text: Text chunk from the agent's response
    - done: Conversation complete (includes conversation_id)
    
    Pass conversation_id to continue an existing conversation.
    """
    async def event_generator():
        async for event in run_agent_stream(message, conversation_id):
            # Format as SSE
            data = json.dumps(event)
            yield f"data: {data}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/tools")
async def list_tools():
    """List all available MCP tools."""
    client = await get_global_client()
    tools = await client.list_tools()
    return {"tools": tools}


@app.post("/conversations")
async def create_conversation():
    """Create a new conversation and return its ID."""
    conv_id = conversations.create_conversation()
    return {"conversation_id": conv_id}


@app.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """Get conversation history."""
    history = conversations.get_history(conversation_id)
    return {"conversation_id": conversation_id, "messages": history}


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation."""
    conversations.delete_conversation(conversation_id)
    return {"status": "deleted", "conversation_id": conversation_id}


@app.post("/conversations/{conversation_id}/clear")
async def clear_conversation(conversation_id: str):
    """Clear conversation history but keep the ID."""
    conversations.clear_conversation(conversation_id)
    return {"status": "cleared", "conversation_id": conversation_id}
