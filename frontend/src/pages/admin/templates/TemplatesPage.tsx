import { useState } from "react";
import { MetaConfigTab } from "./MetaConfigTab";
import { ReplySnippetsTab } from "./ReplySnippetsTab";

type Tab = "meta" | "snippets";

export default function TemplatesPage() {
  const [activeTab, setActiveTab] = useState<Tab>("meta");

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Templates</h1>
      </div>

      {/* Tab bar */}
      <div className="flex gap-1 border-b border-gray-200 mb-6">
        {(
          [
            { key: "meta", label: "Meta / WhatsApp" },
            { key: "snippets", label: "Reply Snippets" },
          ] as { key: Tab; label: string }[]
        ).map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setActiveTab(key)}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
              activeTab === key
                ? "border-gray-900 text-gray-900"
                : "border-transparent text-gray-500 hover:text-gray-700"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === "meta" && <MetaConfigTab />}
      {activeTab === "snippets" && <ReplySnippetsTab />}
    </div>
  );
}
