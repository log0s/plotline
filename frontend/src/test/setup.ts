import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(() => {
  cleanup();
});

// Recharts also parks a hidden text-measurement span on document.body that
// cleanup() does not remove, so a bare screen.getByText() in a chart test can
// match it as a phantom duplicate — scope chart queries to `container`.

// Recharts' ResponsiveContainer measures its parent via ResizeObserver, which
// jsdom does not implement.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
globalThis.ResizeObserver ??= ResizeObserverStub as never;

// useMediaQuery calls matchMedia during the initial render. jsdom has no
// implementation; default to desktop so ParcelInfo takes its non-mobile path.
if (!window.matchMedia) {
  window.matchMedia = (query: string) => ({
    matches: query.includes("min-width: 768px"),
    media: query,
    onchange: null,
    addEventListener: () => {},
    removeEventListener: () => {},
    addListener: () => {},
    removeListener: () => {},
    dispatchEvent: () => false,
  });
}

// framer-motion's whileInView (HowItWorks, FeaturedCards) mounts an
// IntersectionObserver on layout effect, which jsdom does not implement. The
// stub never fires, so those sections stay at their initial variant — the
// elements are in the DOM either way, which is all the queries need.
class IntersectionObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
  takeRecords() {
    return [];
  }
}
globalThis.IntersectionObserver ??= IntersectionObserverStub as never;

// The timeline centres the selected card with Element.scrollTo, which jsdom
// does not implement. Nothing is laid out here, so there is nothing to scroll.
if (!Element.prototype.scrollTo) {
  Element.prototype.scrollTo = () => {};
}
