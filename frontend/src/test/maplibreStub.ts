/**
 * maplibre-gl for jsdom, which has no WebGL.
 *
 * Keeps the sources a map was given, so a test can read which tiles the page
 * would ask for: `shownTiles()` is the tile address of every raster source on
 * every map still mounted.
 */
type Listener = () => void;

interface RasterSource {
  tiles?: string[];
}

const maps: StubMap[] = [];

class StubMap {
  private listeners = new Map<string, Set<Listener>>();
  private sources = new Map<string, RasterSource>();
  private layers: { id: string }[] = [];
  removed = false;
  sourcesAdded = 0;
  zoomsEased = 0;

  constructor() {
    maps.push(this);
    queueMicrotask(() => this.listeners.get("load")?.forEach((fn) => fn()));
  }

  on(event: string, fn: Listener) {
    const set = this.listeners.get(event) ?? new Set<Listener>();
    set.add(fn);
    this.listeners.set(event, set);
    return this;
  }

  off(event: string, fn: Listener) {
    this.listeners.get(event)?.delete(fn);
    return this;
  }

  getStyle() {
    return {
      layers: [...this.layers],
      sources: Object.fromEntries(this.sources),
    };
  }

  getLayer(id: string) {
    return this.layers.find((layer) => layer.id === id);
  }

  getSource(id: string) {
    return this.sources.get(id);
  }

  addSource(id: string, source: RasterSource) {
    this.sourcesAdded += 1;
    this.sources.set(id, source);
  }

  removeSource(id: string) {
    this.sources.delete(id);
  }

  addLayer(layer: { id: string }) {
    this.layers.push(layer);
  }

  removeLayer(id: string) {
    this.layers = this.layers.filter((layer) => layer.id !== id);
  }

  tiles(): string[] {
    return [...this.sources.values()].flatMap((source) => source.tiles ?? []);
  }

  remove() {
    this.removed = true;
  }

  getZoom() {
    return 15;
  }

  getCenter() {
    return { lng: 0, lat: 0 };
  }

  getBearing() {
    return 0;
  }

  getPitch() {
    return 0;
  }

  addControl() {
    return this;
  }

  setPaintProperty() {}
  flyTo() {}
  easeTo() {
    this.zoomsEased += 1;
  }
  jumpTo() {}
}

class Marker {
  setLngLat() {
    return this;
  }

  addTo() {
    return this;
  }

  remove() {}
}

class Control {}

/** One list per mounted map, in the order the maps were created. */
export function shownTiles(): string[][] {
  return maps.filter((map) => !map.removed).map((map) => map.tiles());
}

/**
 * What the page has made the mounted maps do so far: sources added (each one
 * drops the picture and asks for its tiles again) and eases of the zoom.
 */
export function mapWork(): { sourcesAdded: number; zoomsEased: number }[] {
  return maps
    .filter((map) => !map.removed)
    .map(({ sourcesAdded, zoomsEased }) => ({ sourcesAdded, zoomsEased }));
}

export function resetMaps(): void {
  maps.length = 0;
}

export default {
  Map: StubMap,
  Marker,
  NavigationControl: Control,
  AttributionControl: Control,
  ScaleControl: Control,
};
