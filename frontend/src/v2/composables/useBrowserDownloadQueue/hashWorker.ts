import { createSHA256 } from "hash-wasm";

type Sha256Hasher = Awaited<ReturnType<typeof createSHA256>>;

/**
 * A hash stream never silently swaps to an empty hasher after a worker error.
 * That would turn an intact prefix into a false checksum mismatch.
 */
export function createStreamingHasher() {
  let worker: Worker | null = null;
  let fallback: Sha256Hasher | null = null;
  let sequence = 0;

  try {
    worker = new Worker(
      new URL("../../workers/downloadHash.worker.ts", import.meta.url),
      { type: "module" },
    );
  } catch {
    // A supported browser may decline module workers. The initial main-thread
    // fallback still hashes bounded streamed chunks, never a full file buffer.
  }

  const send = (message: object, transfer?: Transferable[]) =>
    new Promise<{ digest?: string }>((resolve, reject) => {
      if (!worker) {
        reject(new Error("hash_worker_unavailable"));
        return;
      }
      const requestId = ++sequence;
      const current = worker;
      const cleanup = () => {
        current.removeEventListener("message", onMessage);
        current.removeEventListener("error", onError);
      };
      const onMessage = (
        event: MessageEvent<{ id: number; error?: string; digest?: string }>,
      ) => {
        if (event.data.id !== requestId) return;
        cleanup();
        if (event.data.error) reject(new Error(event.data.error));
        else resolve(event.data);
      };
      const onError = (event: ErrorEvent) => {
        cleanup();
        reject(event.error ?? new Error(event.message));
      };
      current.addEventListener("message", onMessage);
      current.addEventListener("error", onError);
      current.postMessage({ ...message, id: requestId }, transfer ?? []);
    });

  const failWorker = () => {
    worker?.terminate();
    worker = null;
    throw new Error("hash_worker_failed");
  };

  return {
    async reset(): Promise<void> {
      if (worker) {
        try {
          await send({ type: "reset" });
          return;
        } catch {
          worker?.terminate();
          worker = null;
        }
      }
      fallback = await createSHA256();
    },
    async update(chunk: Uint8Array): Promise<void> {
      if (worker) {
        const copy = chunk.slice();
        try {
          await send({ type: "update", chunk: copy.buffer }, [copy.buffer]);
          return;
        } catch {
          failWorker();
        }
      }
      if (!fallback) throw new Error("hash_unavailable");
      fallback.update(chunk);
    },
    async digest(): Promise<string> {
      if (worker) {
        try {
          const result = await send({ type: "digest" });
          if (!result.digest) throw new Error("hash_digest_missing");
          return result.digest;
        } catch {
          failWorker();
        }
      }
      if (!fallback) throw new Error("hash_unavailable");
      return fallback.digest();
    },
    close(): void {
      worker?.terminate();
    },
  };
}
