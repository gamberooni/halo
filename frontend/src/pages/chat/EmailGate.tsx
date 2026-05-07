import { useState, type FormEvent } from "react";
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
      const custRes = await api.get("/customers", { params: { email } });
      const customers: { id: string; linked_to?: { id: string; name: string } | null }[] = custRes.data;
      let customerId: string;
      if (Array.isArray(customers) && customers.length > 0) {
        const cust = customers[0];
        customerId = cust.linked_to ? cust.linked_to.id : cust.id;
      } else {
        const createRes = await api.post("/customers", { name, email });
        customerId = createRes.data.id;
      }
      const convRes = await api.post("/chat/conversations", {
        customer_id: customerId,
        name,
        email,
      });
      onConversationCreated(convRes.data.id);
    } catch {
      alert("Failed to start conversation. Please try again.");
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
