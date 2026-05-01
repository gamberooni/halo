import { useNavigate } from "react-router-dom";
import { useOutlet } from "../../lib/outletContext";
import { useAuth } from "../../lib/auth";

export default function OutletSelectPage() {
  const { user } = useAuth();
  const { outletList, setSelectedOutletId } = useOutlet();
  const navigate = useNavigate();

  // For admin show all outlets; for outlet_admin show only their assigned ones
  const selectableOutlets =
    user?.role === "admin"
      ? outletList
      : outletList.filter((o) => user?.outlet_ids?.includes(o.id));

  function selectOutlet(id: string) {
    setSelectedOutletId(id);
    navigate("/outlet/appointments");
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-6">
      <div className="w-full max-w-lg">
        <h1 className="text-2xl font-bold mb-2 text-center">Select Outlet</h1>
        <p className="text-sm text-gray-500 text-center mb-6">
          Choose which outlet you want to manage.
        </p>
        {selectableOutlets.length === 0 ? (
          <p className="text-sm text-gray-400 text-center">Loading outlets…</p>
        ) : (
          <div className="space-y-3">
            {selectableOutlets.map((o) => (
              <button
                key={o.id}
                onClick={() => selectOutlet(o.id)}
                className="w-full text-left p-4 bg-white border border-gray-200 rounded-lg hover:border-gray-400 hover:shadow-sm transition-all"
              >
                <div className="font-medium">{o.name}</div>
                {o.address && (
                  <div className="text-sm text-gray-500 mt-0.5">{o.address}</div>
                )}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
