import { useState, useRef, useEffect, useCallback, useMemo } from "react";
import Fuse from "fuse.js";

export interface CustomerOption {
  id: string;
  name: string;
  email: string;
  phone: string | null;
}

interface Props {
  customers: CustomerOption[];
  value: CustomerOption | null;
  onChange: (customer: CustomerOption | null) => void;
  onAddNew?: () => void;
  placeholder?: string;
  disabled?: boolean;
}

export function CustomerSearchInput({
  customers,
  value,
  onChange,
  onAddNew,
  placeholder = "Search by name, email or phone…",
  disabled = false,
}: Props) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const fuse = useMemo(
    () =>
      new Fuse(customers, {
        keys: ["name", "email", "phone"],
        threshold: 0.4,
        includeScore: true,
      }),
    [customers],
  );

  const results = useMemo<CustomerOption[]>(() => {
    if (!query.trim()) return customers.slice(0, 8);
    return fuse
      .search(query)
      .slice(0, 8)
      .map((r) => r.item);
  }, [query, fuse, customers]);

  // Close on outside click
  const handleClickOutside = useCallback((e: MouseEvent) => {
    if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
      setOpen(false);
    }
  }, []);

  useEffect(() => {
    if (open) {
      document.addEventListener("mousedown", handleClickOutside);
      return () => document.removeEventListener("mousedown", handleClickOutside);
    }
  }, [open, handleClickOutside]);

  function handleSelect(c: CustomerOption) {
    onChange(c);
    setQuery("");
    setOpen(false);
  }

  function handleClear() {
    onChange(null);
    setQuery("");
    inputRef.current?.focus();
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (!open) {
      if (e.key === "ArrowDown" || e.key === "Enter") setOpen(true);
      return;
    }
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((i) => Math.min(i + 1, results.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (results[activeIndex]) handleSelect(results[activeIndex]);
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  }

  // Reset active index when results change
  useEffect(() => setActiveIndex(0), [results]);

  // If a customer is selected, show chip
  if (value) {
    return (
      <div className="flex items-center gap-2 h-10 rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
        <span className="font-medium text-gray-900 truncate">{value.name}</span>
        <span className="text-gray-400">·</span>
        <span className="text-gray-500 truncate">{value.email}</span>
        {value.phone && (
          <>
            <span className="text-gray-400">·</span>
            <span className="text-gray-500 truncate">{value.phone}</span>
          </>
        )}
        {!disabled && (
          <button
            type="button"
            onClick={handleClear}
            className="ml-auto shrink-0 text-gray-400 hover:text-gray-700 font-medium leading-none"
            aria-label="Clear selection"
          >
            ✕
          </button>
        )}
      </div>
    );
  }

  return (
    <div ref={containerRef} className="relative">
      <input
        ref={inputRef}
        type="text"
        value={query}
        disabled={disabled}
        placeholder={placeholder}
        className="flex h-10 w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:border-transparent disabled:opacity-50"
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={handleKeyDown}
        autoComplete="off"
      />
      {open && (
        <div className="absolute top-full left-0 right-0 mt-1 bg-white border border-gray-200 rounded-md shadow-lg z-50 overflow-hidden">
          {results.length > 0 ? (
            <ul className="max-h-56 overflow-y-auto py-1">
              {results.map((c, i) => (
                <li
                  key={c.id}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    handleSelect(c);
                  }}
                  onMouseEnter={() => setActiveIndex(i)}
                  className={`px-3 py-2 cursor-pointer ${
                    i === activeIndex ? "bg-gray-100" : "hover:bg-gray-50"
                  }`}
                >
                  <div className="font-medium text-sm text-gray-900">{c.name}</div>
                  <div className="text-xs text-gray-500 truncate">
                    {c.email}
                    {c.phone && <span> · {c.phone}</span>}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <div className="px-3 py-2 text-sm text-gray-500">No matching customers</div>
          )}
          {onAddNew && (
            <div className="border-t border-gray-100">
              <button
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault();
                  setOpen(false);
                  onAddNew();
                }}
                className="w-full text-left px-3 py-2 text-sm text-blue-600 hover:bg-blue-50 font-medium"
              >
                + Add as new customer
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
