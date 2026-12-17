import { effectScope, getCurrentScope, onScopeDispose, watch } from "vue";
import socket from "@/services/socket";
import storeAuth from "@/stores/auth";
import { useDownloadOrdersStore } from "@/v2/stores/downloadOrders";

let owners = 0;
let stopLifecycle: (() => void) | undefined;

/** Install one authenticated, application-lifetime order hydration owner. */
export function installDownloadOrderLifecycle(): void {
  if (!getCurrentScope())
    throw new Error("Download order lifecycle requires an owner scope");
  owners += 1;
  let released = false;
  onScopeDispose(() => {
    if (released) return;
    released = true;
    owners -= 1;
    if (!owners) {
      stopLifecycle?.();
      stopLifecycle = undefined;
    }
  });
  if (owners > 1) return;
  const scope = effectScope(true);
  stopLifecycle = () => scope.stop();
  scope.run(() => {
    const auth = storeAuth();
    const orders = useDownloadOrdersStore();
    const hydrate = (userId: number | undefined) => {
      if (userId === undefined) {
        orders.clear();
        return;
      }
      void orders.hydrate(userId).catch((error) => console.error(error));
    };
    watch(() => auth.user?.id, hydrate, { immediate: true });
    const resync = () => {
      const userId = auth.user?.id;
      if (userId !== undefined)
        void orders.resync(userId).catch((error) => console.error(error));
    };
    socket.on("connect", resync);
    onScopeDispose(() => socket.off("connect", resync));
  });
}
