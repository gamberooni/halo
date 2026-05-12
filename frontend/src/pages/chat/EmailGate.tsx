import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import api from "../../api/axios-instance";
import { Card, CardHeader, CardTitle, CardContent, Input, Button } from "../../components/ui";

export default function EmailGate({
  onConversationCreated,
}: {
  onConversationCreated: (id: string) => void;
}) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const convRes = await api.post("/chat/conversations", {
        name,
        email,
        customer_id: "",
        platform: "web",
      });
      onConversationCreated(convRes.data?.id);
    } catch (err: unknown) {
      console.error("Failed to start conversation", err);
      toast.error("Failed to start conversation. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle>Welcome</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-gray-500 mb-4">
            Enter your details to start chatting with our booking assistant.
          </p>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Name</label>
              <Input
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Email</label>
              <Input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? "Starting..." : "Start Chat"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
