import "@testing-library/jest-dom/vitest";

// jsdom doesn't implement ResizeObserver — cmdk requires it
if (typeof ResizeObserver === "undefined") {
  globalThis.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}

// jsdom doesn't implement scrollIntoView — cmdk calls it on list items
if (!window.HTMLElement.prototype.scrollIntoView) {
  Object.assign(window.HTMLElement.prototype, { scrollIntoView() {} });
}
