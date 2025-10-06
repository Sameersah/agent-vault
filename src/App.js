import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import ChatInterface from './components/ChatInterface';
import AdminConsole from './components/AdminConsole';
import Login from './components/Login';
import './App.css';

function App() {
  return (
    <Router>
      <div className="App">
        <Routes>
          <Route path="/" element={<Login />} />
          <Route path="/chat" element={<ChatInterface />} />
          <Route path="/admin" element={<AdminConsole />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
