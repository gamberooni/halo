import { useState, useRef, useEffect, useMemo, useCallback } from "react";
import Fuse from "fuse.js";
import { CheckIcon, ChevronsUpDown } from "lucide-react";
import { Popover, PopoverContent, PopoverTrigger } from "./popover";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "./command";
import { cn } from "@/lib/utils";
import { CUSTOMER_SEARCH_THRESHOLD, CUSTOMER_SEARCH_LIMIT } from "@/lib/constants";

export function MultiSelectFilter<T extends { id: string; name: string }>({
  label,
  items,
  selected,
  onChange,
}: {
  label: string;
  items: T[];
  selected: Set<string>;
  onChange: (selected: Set<string>) => void;
}) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");

  const visible = useMemo(() => {
    if (!search.trim()) return items;
    const q = search.toLowerCase();
    return items.filter((i) => i.name.toLowerCase().includes(q));
  }, [items, search]);

  const allVisibleSelected = visible.length > 0 && visible.every((i) => selected.has(i.id));

  function toggle(id: string) {
    const next = new Set(selected);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    onChange(next);
  }

  function toggleAll() {
    const next = new Set(selected);
    if (allVisibleSelected) {
      visible.forEach((i) => next.delete(i.id));
    } else {
      visible.forEach((i) => next.add(i.id));
    }
    onChange(next);
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          className="h-9 rounded-md border border-input bg-background px-3 text-sm font-medium hover:bg-accent flex items-center gap-2"
        >
          {label}
          {selected.size > 0 && (
            <span className="bg-primary text-primary-foreground rounded-full px-1.5 py-0.5 text-xs">
              {selected.size}
            </span>
          )}
          <ChevronsUpDown className="ml-1 size-3.5 opacity-50 shrink-0" />
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-64 p-0" align="start">
        <Command>
          <CommandInput
            placeholder="Search..."
            value={search}
            onValueChange={setSearch}
          />
          <CommandList>
            <CommandEmpty>No matches</CommandEmpty>
            <CommandGroup>
              {/* Select-all toggle */}
              {visible.length > 0 && (
                <CommandItem
                  onSelect={toggleAll}
                  className="text-muted-foreground font-medium"
                >
                  <span
                    className={cn(
                      "mr-2 flex size-4 items-center justify-center rounded-sm border border-primary",
                      allVisibleSelected ? "bg-primary text-primary-foreground" : "opacity-50",
                    )}
                  >
                    {allVisibleSelected && <CheckIcon className="size-3" />}
                  </span>
                  {allVisibleSelected ? "Deselect all" : "Select all"}
                </CommandItem>
              )}
              {visible.map((item) => (
                <CommandItem key={item.id} onSelect={() => toggle(item.id)}>
                  <span
                    className={cn(
                      "mr-2 flex size-4 items-center justify-center rounded-sm border border-primary",
                      selected.has(item.id) ? "bg-primary text-primary-foreground" : "opacity-50",
                    )}
                  >
                    {selected.has(item.id) && <CheckIcon className="size-3" />}
                  </span>
                  {item.name}
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}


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

/**
 * Searchable combobox for selecting a customer from a pre-loaded list.
 *
 * Uses Fuse.js for fuzzy matching (threshold: `CUSTOMER_SEARCH_THRESHOLD`,
 * limit: `CUSTOMER_SEARCH_LIMIT`). Supports keyboard navigation (ArrowUp/Down,
 * Enter, Escape) and an optional "+ Add new customer" action.
 *
 * @param customers  Full list of customers to search through.
 * @param value      Currently selected customer or null.
 * @param onChange   Called with the selected customer, or null to clear.
 * @param onAddNew   Optional callback shown as a "+ Add new" option when no results match.
 */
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
        threshold: CUSTOMER_SEARCH_THRESHOLD,
        includeScore: true,
      }),
    [customers],
  );

  const results = useMemo<CustomerOption[]>(() => {
    if (!query.trim()) return customers.slice(0, CUSTOMER_SEARCH_LIMIT);
    return fuse
      .search(query)
      .slice(0, CUSTOMER_SEARCH_LIMIT)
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
