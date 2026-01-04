import React, { useState, useEffect, useRef } from "react";
import "./ChatWindow.css";
import { streamMessage } from "../api/api";
import { marked } from "marked";

const quickActions = [
  { icon: "🔍", label: "Search topics", query: "What topics have been discussed in recent tech hearings?" },
  { icon: "💬", label: "Find quotes", query: "Find notable quotes about AI regulation from congressional hearings" },
  { icon: "⚖️", label: "Compare views", query: "Compare different perspectives on data privacy in testimony" },
  { icon: "📅", label: "Timeline", query: "How has discussion of cryptocurrency evolved in Congress?" },
  { icon: "📋", label: "Legislation", query: "What legislation has been discussed in recent technology hearings?" },
  { icon: "🔎", label: "Fact check", query: "What evidence exists in testimony about social media's impact on youth?" },
];

function ChatWindow() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [status, setStatus] = useState("");
  const [conversationId, setConversationId] = useState(null);
  const messagesEndRef = useRef(null);
  const messagesAreaRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToTop = () => {
    messagesAreaRef.current?.scrollTo({ top: 0, behavior: "smooth" });
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Scroll to top on initial mount
  useEffect(() => {
    scrollToTop();
  }, []);

  // Scroll to bottom when messages are added (but not on initial mount)
  useEffect(() => {
    if (messages.length > 0) {
      scrollToBottom();
    }
  }, [messages, status]);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSend = async (query) => {
    const messageText = query || input.trim();
    if (!messageText || isLoading) return;

    setInput("");
    setIsLoading(true);
    setStatus("Searching...");

    // Add user message
    setMessages(prev => [...prev, { role: "user", content: messageText }]);

    // Stream response
    let fullResponse = "";
    let hasError = false;

    await streamMessage(messageText, (event) => {
      switch (event.type) {
        case "tool_call":
          setStatus(`Using ${event.name}...`);
          break;
        case "tool_result":
          setStatus("Processing results...");
          break;
        case "text":
          fullResponse += event.content || "";
          setMessages(prev => {
            const newMessages = [...prev];
            const lastMsg = newMessages[newMessages.length - 1];
            if (lastMsg?.role === "assistant" && lastMsg?.streaming) {
              lastMsg.content = fullResponse;
            } else {
              newMessages.push({ role: "assistant", content: fullResponse, streaming: true });
            }
            return newMessages;
          });
          setStatus("");
          break;
        case "error":
          hasError = true;
          setMessages(prev => [...prev, { role: "error", content: event.message }]);
          setStatus("");
          break;
        case "done":
          // Store conversation_id for future messages
          if (event.conversation_id) {
            setConversationId(event.conversation_id);
          }
          setMessages(prev => {
            const newMessages = [...prev];
            const lastMsg = newMessages[newMessages.length - 1];
            if (lastMsg?.streaming) {
              lastMsg.streaming = false;
            }
            return newMessages;
          });
          setStatus("");
          break;
        default:
          break;
      }
    }, conversationId);

    setIsLoading(false);
    setStatus("");
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const renderMarkdown = (content) => {
    return { __html: marked(content || "", { breaks: true }) };
  };

  return (
    <div className="chat-container">
      <div className="messages-area" ref={messagesAreaRef}>
        {messages.length === 0 ? (
          <div className="welcome">
            <div className="welcome-icon">⚖️</div>
            <h2>Welcome to Congressional Testimony Search</h2>
            <p>
              Search through congressional hearing transcripts, find quotes,
              compare speaker positions, and analyze legislative testimony.
            </p>
            <div className="quick-actions">
              {quickActions.map((action, i) => (
                <button
                  key={i}
                  className="quick-action"
                  onClick={() => handleSend(action.query)}
                  disabled={isLoading}
                >
                  <span className="quick-icon">{action.icon}</span>
                  <div className="quick-action-content">
                    <span className="quick-action-label">{action.label}</span>
                    <span className="quick-action-query">{action.query}</span>
                  </div>
                </button>
              ))}
            </div>
            <div className="stats">
              237,000+ testimony chunks • 500+ hearings indexed
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg, i) => (
              <div key={i} className={`message-row ${msg.role}`}>
                <div className={`message ${msg.role}`}>
                  {msg.role === "user" ? (
                    <span>{msg.content}</span>
                  ) : msg.role === "error" ? (
                    <span className="error-text">⚠️ {msg.content}</span>
                  ) : (
                    <div 
                      className="markdown-content"
                      dangerouslySetInnerHTML={renderMarkdown(msg.content)}
                    />
                  )}
                  {msg.streaming && <span className="cursor">|</span>}
                </div>
              </div>
            ))}
            {status && (
              <div className="status-row">
                <div className="status">
                  <span className="status-dot"></span>
                  {status}
                </div>
              </div>
            )}
          </>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="input-area">
        <div className="input-wrapper">
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask about congressional testimony..."
            disabled={isLoading}
          />
          <button 
            className="send-button" 
            onClick={() => handleSend()}
            disabled={isLoading || !input.trim()}
          >
            {isLoading ? (
              <span className="loading-spinner"></span>
            ) : (
              "Send"
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

export default ChatWindow;

