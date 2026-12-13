export interface GridSettings {
  enabled: boolean;
  size: number;
  thickness: number;
  offset_x: number;
  offset_y: number;
  color: "white" | "black" | "red" | "gold" | "blue" | "green";
}

export interface DisplayState {
  active_media_path: string | null;
  pending_media_path: string | null;
  applied: boolean;
  grid: GridSettings;
  updated_at: string | null;
}

export interface MediaEntry {
  name: string;
  relative_path: string;
  kind: "file" | "folder";
  parent_path: string;
  size: number | null;
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = "Request failed";
    try {
      const payload = await response.json();
      message = payload.detail || payload.message || message;
    } catch {
      // Ignore parse failure and use the generic message.
    }
    throw new Error(message);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export async function listMedia(path = ""): Promise<MediaEntry[]> {
  const url = new URL("/api/media", window.location.origin);
  if (path) {
    url.searchParams.set("path", path);
  }
  const payload = await parseResponse<{ entries: MediaEntry[] }>(await fetch(url));
  return payload.entries;
}

export async function uploadMedia(parentPath: string, file: File): Promise<MediaEntry> {
  const formData = new FormData();
  formData.append("parent_path", parentPath);
  formData.append("file", file);
  const payload = await parseResponse<{ entry: MediaEntry }>(
    await fetch("/api/media/upload", {
      method: "POST",
      body: formData,
    }),
  );
  return payload.entry;
}

export async function createFolder(parentPath: string, folderName: string): Promise<MediaEntry> {
  const payload = await parseResponse<{ entry: MediaEntry }>(
    await fetch("/api/media/folder", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ parent_path: parentPath, folder_name: folderName }),
    }),
  );
  return payload.entry;
}

export async function renameMedia(sourcePath: string, newName: string): Promise<MediaEntry> {
  const payload = await parseResponse<{ entry: MediaEntry }>(
    await fetch("/api/media/rename", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source_path: sourcePath, new_name: newName }),
    }),
  );
  return payload.entry;
}

export async function deleteMedia(targetPath: string): Promise<void> {
  await parseResponse<void>(
    await fetch("/api/media", {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target_path: targetPath }),
    }),
  );
}

export async function getDisplayState(): Promise<DisplayState> {
  return parseResponse<DisplayState>(await fetch("/api/display-state"));
}

export async function updateDisplayState(body: Partial<DisplayState>): Promise<DisplayState> {
  return parseResponse<DisplayState>(
    await fetch("/api/display-state", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  );
}

export async function applyDisplay(activeMediaPath: string): Promise<DisplayState> {
  return parseResponse<DisplayState>(
    await fetch("/api/display-state/apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ active_media_path: activeMediaPath, applied: true }),
    }),
  );
}

export interface NetworkStatus {
  attempt: number;
  mode: "auto" | "runtime" | "provision" | "connecting" | "recovering" | "standalone";
  message: string;
  ssid: string;
  address: string;
  controller_url: string;
  hotspot_ssid: string;
  hotspot_address: string;
  enabled: boolean;
}

export interface WifiNetwork {
  ssid: string;
  signal: number;
  secured: boolean;
}

export async function getNetworkStatus() {
  return parseResponse<NetworkStatus>(await fetch("/api/provision/network-status", {
    cache: "no-store",
    signal: AbortSignal.timeout(4500),
  }));
}

export async function scanNetworks() {
  return parseResponse<{ networks: WifiNetwork[]; cached: boolean }>(
    await fetch("/api/provision/networks", { cache: "no-store" }),
  );
}

export async function startStandalone() {
  return parseResponse<{ controller_url: string }>(
    await fetch("/api/provision/standalone", { method: "POST" }),
  );
}

export async function provisionWifi(ssid: string, password: string) {
  return parseResponse<{ message: string }>(
    await fetch("/api/provision/wifi", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ssid, password: password || null }),
      signal: AbortSignal.timeout(6000),
    }),
  );
}

export function mediaUrl(path: string) {
  return `/media/${path.split("/").map(encodeURIComponent).join("/")}`;
}
