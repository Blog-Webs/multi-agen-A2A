"use client";

import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, Bot, Terminal, ShieldAlert, FileText, CheckCircle, BrainCircuit } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function AgentVerseHome() {
  const [messages, setMessages] = useState<{ id: string; role: "user" | "assistant"; content: string }[]>([
    {
      id: "welcome",
      role: "assistant",
      content: "Welcome to AgentVerse. I am your orchestration agent. What complex task can we solve today?"
    }
  ]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const endOfMessagesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endOfMessagesRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isTyping]);

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const newMsg = { id: Date.now().toString(), role: "user" as const, content: input.trim() };
    setMessages(prev => [...prev, newMsg]);
    setInput("");
    setIsTyping(true);

    // Mock response for now
    setTimeout(() => {
      setIsTyping(false);
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: "assistant",
        content: "I've started a new workflow to handle that request. The Supervisor Agent is currently decomposing the task into steps."
      }]);
    }, 2000);
  };

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar - Agents & Workflows Status */}
      <aside className="w-72 glass-panel hidden md:flex flex-col z-10 relative">
        <div className="p-6 border-b border-white/10">
          <div className="flex items-center gap-3 text-primary">
            <BrainCircuit className="w-8 h-8" />
            <h1 className="text-2xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-500">
              AgentVerse
            </h1>
          </div>
          <p className="text-xs text-muted-foreground mt-2">v1.0.0 — Enterprise OS</p>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-6">
          <div>
            <h3 className="text-sm font-semibold text-white/70 mb-3 flex items-center gap-2">
              <Terminal className="w-4 h-4" /> Active Agents
            </h3>
            <div className="space-y-2">
              {[
                { name: "Supervisor", status: "idle", icon: ShieldAlert },
                { name: "Planner", status: "running", icon: FileText },
                { name: "Writer", status: "idle", icon: Bot },
              ].map((agent, i) => (
                <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-white/5 border border-white/5">
                  <div className="flex items-center gap-2 text-sm">
                    <agent.icon className="w-4 h-4 text-purple-400" />
                    {agent.name}
                  </div>
                  {agent.status === "running" ? (
                    <span className="flex w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                  ) : (
                    <span className="flex w-2 h-2 rounded-full bg-white/20"></span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="flex-1 flex flex-col relative z-0">
        {/* Header */}
        <header className="h-16 glass border-b border-white/5 flex items-center justify-between px-6 z-10">
          <h2 className="text-lg font-medium text-white/90">Current Session</h2>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono text-green-400 bg-green-400/10 px-2 py-1 rounded-full flex items-center gap-1">
              <CheckCircle className="w-3 h-3" /> System Healthy
            </span>
          </div>
        </header>

        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto p-6 scroll-smooth">
          <div className="max-w-3xl mx-auto space-y-6">
            <AnimatePresence>
              {messages.map((msg) => (
                <motion.div
                  key={msg.id}
                  initial={{ opacity: 0, y: 10, scale: 0.98 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[85%] p-4 rounded-2xl ${
                      msg.role === "user"
                        ? "bg-gradient-to-br from-blue-600 to-indigo-700 text-white shadow-lg"
                        : "glass-card text-white/90"
                    }`}
                  >
                    {msg.role === "assistant" && (
                      <div className="flex items-center gap-2 mb-2 text-purple-400 text-xs font-semibold uppercase tracking-wider">
                        <Bot className="w-3 h-3" /> AgentVerse
                      </div>
                    )}
                    <p className="leading-relaxed whitespace-pre-wrap">{msg.content}</p>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
            
            {isTyping && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex justify-start"
              >
                <div className="glass-card p-4 rounded-2xl flex items-center gap-2 text-white/50">
                  <div className="w-2 h-2 rounded-full bg-purple-400 animate-bounce" style={{ animationDelay: '0ms' }} />
                  <div className="w-2 h-2 rounded-full bg-purple-400 animate-bounce" style={{ animationDelay: '150ms' }} />
                  <div className="w-2 h-2 rounded-full bg-purple-400 animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              </motion.div>
            )}
            <div ref={endOfMessagesRef} />
          </div>
        </div>

        {/* Input Area */}
        <div className="p-6 bg-gradient-to-t from-background via-background/80 to-transparent">
          <div className="max-w-3xl mx-auto">
            <form onSubmit={handleSend} className="relative group">
              <div className="absolute -inset-0.5 bg-gradient-to-r from-blue-500 to-purple-600 rounded-2xl blur opacity-30 group-hover:opacity-50 transition duration-500"></div>
              <div className="relative flex items-center bg-background/80 backdrop-blur-xl border border-white/10 rounded-2xl shadow-2xl p-2">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Describe your task..."
                  className="flex-1 bg-transparent border-none text-white focus:outline-none focus:ring-0 px-4 py-3 placeholder:text-white/30"
                />
                <Button 
                  type="submit" 
                  variant="glass" 
                  size="icon" 
                  className="rounded-xl mr-1 h-12 w-12 flex items-center justify-center bg-blue-600/20 hover:bg-blue-600/40 border-blue-500/30 text-blue-400"
                  disabled={!input.trim()}
                >
                  <Send className="w-5 h-5" />
                </Button>
              </div>
            </form>
            <div className="text-center mt-3 text-xs text-white/30">
              AgentVerse utilizes an ecosystem of specialized agents to execute complex workflows.
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
