import { useEffect, useRef } from "react";

interface ChatMessage {
  role: string;
  content: string;
}

export default function ConversationThread({ messages }: { messages: ChatMessage[] }) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-3">
      {messages.length === 0 && (
        <p className="text-center text-gray-400 text-sm mt-8">Send a message to start chatting</p>
      )}
      {messages.map((msg, i) => (
        <div key={i} className={`flex ${msg.role === "customer" ? "justify-end" : "justify-start"}`}>
          <div className={`max-w-[80%] px-4 py-2 rounded-2xl text-sm ${
            msg.role === "customer"
              ? "bg-blue-500 text-white"
              : msg.role === "staff"
              ? "bg-purple-100 text-purple-800"
              : "bg-gray-100 text-gray-800"
          }`}>
            <p className="whitespace-pre-wrap">{msg.content}</p>
          </div>
        </div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
