import { onMounted, onUnmounted, ref } from "vue";

import { getNetworkStatus, type NetworkStatus } from "./api";

// The monitor stays on loopback while the phone loses its connection during handoff.
export function useNetworkStatus() {
  const status = ref<NetworkStatus>();
  const offline = ref(false);
  let timer: number;
  let stopped = false;

  async function refresh() {
    try {
      status.value = await getNetworkStatus();
      offline.value = false;
    } catch {
      offline.value = true;
    }
    if (!stopped) timer = window.setTimeout(refresh, 2000);
  }

  onMounted(refresh);
  onUnmounted(() => {
    stopped = true;
    window.clearTimeout(timer);
  });
  return { status, offline };
}
