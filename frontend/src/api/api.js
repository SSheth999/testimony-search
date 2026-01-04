const API_BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

export const streamMessage = async (message, onEvent, conversationId = null) => {
  let url = `${API_BASE}/chat/stream?message=${encodeURIComponent(message)}`;
  if (conversationId) {
    url += `&conversation_id=${encodeURIComponent(conversationId)}`;
  }
  
  try {
    const response = await fetch(url);
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    
    while (true) {
      const { done, value } = await reader.read();
      
      if (done) break;
      
      buffer += decoder.decode(value, { stream: true });
      
      // Process complete SSE events
      const events = buffer.split("\n\n");
      buffer = events.pop() || "";
      
      for (const eventStr of events) {
        if (eventStr.startsWith("data: ")) {
          try {
            const event = JSON.parse(eventStr.slice(6));
            onEvent(event);
          } catch (e) {
            console.error("Failed to parse event:", e);
          }
        }
      }
    }
  } catch (error) {
    onEvent({ type: "error", message: error.message });
  }
};

export const checkHealth = async () => {
  try {
    const response = await fetch(`${API_BASE}/health`);
    return response.ok;
  } catch {
    return false;
  }
};

