import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import api from "../../../api/axios-instance";
import { useAuth } from "../../../lib/auth";
import { Card, CardHeader, CardTitle, CardContent, Input, Button } from "../../../components/ui";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const { setToken } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const res = await api.post("/auth/login", { email, password });
      const user = res.data.user;
      setToken(res.data.access_token, user);
      if (user?.must_change_password) {
        navigate("/admin/change-password");
      } else if (user) {
        if (user.role === "admin") {
          navigate("/admin");
        } else if (user.role === "outlet_admin") {
          if (user.outlet_ids.length === 1) {
            navigate("/outlet/appointments");
          } else {
            navigate("/outlet/select");
          }
        } else if (user.role === "staff") {
          navigate("/staff/appointments");
        } else {
          navigate("/admin");
        }
      } else {
        navigate("/admin");
      }
    } catch {
      setError("Invalid email or password");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <Card className="w-full max-w-sm">
        <CardHeader><CardTitle>Admin Login</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            <Input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            <Button type="submit" className="w-full">Sign In</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
