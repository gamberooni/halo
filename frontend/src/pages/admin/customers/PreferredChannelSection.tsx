import { useState, useCallback } from "react";
import api from "../../../api/axios-instance";
import { Button } from "../../../components/ui";
import type { Customer } from "./types";
import { PLATFORM_CHANNEL_LABELS, PLATFORM_OPTIONS } from "./constants";

export function PreferredChannelSection({
  customer,
  onCustomerUpdate,
}: {
  customer: Customer;
  onCustomerUpdate: (updated: Customer) => void;
}) {
  const [dropdownOpen, setDropdownOpen] = useState(false);

  const handleSelect = useCallback(
    async (platform: string | null) => {
      setDropdownOpen(false);
      try {
        if (platform === null) {
          const res = await api.patch(`/customers/${customer.id}`, {
            clear_preferred_channel: true,
          });
          onCustomerUpdate(res.data);
        } else {
          const res = await api.patch(`/customers/${customer.id}`, {
            preferred_channel: platform,
          });
          onCustomerUpdate(res.data);
        }
      } catch (err) {
        console.warn("Failed to update preferred channel", err);
      }
    },
    [customer.id, onCustomerUpdate],
  );

  const badgeInfo = customer.preferred_channel
    ? PLATFORM_CHANNEL_LABELS[customer.preferred_channel] ?? {
        label: customer.preferred_channel,
        color: "bg-gray-100 text-gray-800",
      }
    : null;

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-900">Preferred Channel</h3>
        <div className="relative">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setDropdownOpen((prev) => !prev)}
          >
            <span className="sr-only">Edit preferred channel</span>
            ✎
          </Button>
          {dropdownOpen && (
            <div className="absolute right-0 top-full mt-1 z-50 w-36 rounded-md border border-gray-200 bg-white shadow-lg">
              {PLATFORM_OPTIONS.map((p) => (
                <button
                  key={p}
                  className="block w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-gray-100"
                  onClick={() => handleSelect(p)}
                >
                  {PLATFORM_CHANNEL_LABELS[p].label}
                </button>
              ))}
              <hr className="border-gray-100" />
              <button
                className="block w-full text-left px-3 py-2 text-sm text-gray-500 hover:bg-gray-100"
                onClick={() => handleSelect(null)}
              >
                Clear
              </button>
            </div>
          )}
        </div>
      </div>
      <div className="flex items-center gap-2">
        {badgeInfo ? (
          <>
            <span
              className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${badgeInfo.color}`}
            >
              {badgeInfo.label}
            </span>
            {customer.preferred_channel_manual && (
              <span className="text-xs text-gray-400">(manual)</span>
            )}
          </>
        ) : (
          <span className="text-sm text-gray-400">Not set</span>
        )}
      </div>
    </div>
  );
}
