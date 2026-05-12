import { useState } from "react";
import EmailGate from "./EmailGate";
import ConversationThread from "./ConversationThread";
import ChatInput from "./ChatInput";
import { useWebSocket } from "../../lib/useWebSocket";
import { SESSION_KEY_CONVERSATION_ID } from "../../lib/constants";

export default function ChatApp() {
  const [conversationId, setConversationId] = useState<string | null>(
    sessionStorage.getItem(SESSION_KEY_CONVERSATION_ID),
  );

  const { messages, sendMessage, connected, terminated } = useWebSocket(conversationId);

  if (!conversationId) {
    return <EmailGate onConversationCreated={(id: string) => {
      sessionStorage.setItem(SESSION_KEY_CONVERSATION_ID, id);
      setConversationId(id);
    }} />;
  }

  function connectionStatusClass() {
    if (connected) return "text-green-500";
    if (terminated) return "text-gray-400";
    return "text-red-500";
  }

  return (
    <div className="flex flex-col h-screen max-w-lg mx-auto bg-white">
      <header className="px-4 py-3 border-b border-gray-200">
        <h1 className="text-lg font-semibold">Booking Assistant</h1>
        <p className={`text-xs ${connectionStatusClass()}`}>
          {connected ? "Connected" : terminated ? "Session ended" : "Reconnecting..."}
        </p>
      </header>
      <ConversationThread messages={messages} />
      {terminated ? (
        <div className="border-t border-gray-200 px-4 py-4 text-center text-sm text-gray-500 bg-gray-50">
          This conversation has ended.{" "}
          <button
            className="text-blue-600 hover:underline"
            onClick={() => {
              sessionStorage.removeItem(SESSION_KEY_CONVERSATION_ID);
              setConversationId(null);
            }}
          >
            Start a new one
          </button>
        </div>
      ) : (
        <ChatInput onSend={sendMessage} />
      )}
    </div>
  );
}
