import React from "react";
import "./App.css";
import ChatWindow from "./components/ChatWindow";

function App() {
  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <span className="header-icon">🏛️</span>
          <h1>Congressional Testimony Search</h1>
        </div>
      </header>
      <ChatWindow />
    </div>
  );
}

export default App;

