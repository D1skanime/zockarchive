const DATABASE_NAME = "za-download-parts";
const DATABASE_VERSION = 1;
const PART_STORE = "parts";
const ROOT_STORE = "roots";

export interface CommittedPart {
  key: string;
  orderId: string;
  entryId: string;
  destination: string;
  expectedBytes: number;
  expectedSha256: string | null;
  committedAt: number;
}

interface StoredRoot {
  orderId: string;
  handle: FileSystemDirectoryHandle;
}

function openJournal(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, DATABASE_VERSION);
    request.onerror = () =>
      reject(request.error ?? new Error("journal_open_failed"));
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(PART_STORE)) {
        database.createObjectStore(PART_STORE, { keyPath: "key" });
      }
      if (!database.objectStoreNames.contains(ROOT_STORE)) {
        database.createObjectStore(ROOT_STORE, { keyPath: "orderId" });
      }
    };
    request.onsuccess = () => resolve(request.result);
  });
}

function requestResult<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onerror = () =>
      reject(request.error ?? new Error("journal_request_failed"));
    request.onsuccess = () => resolve(request.result);
  });
}

async function transaction<T>(
  storeName: string,
  mode: IDBTransactionMode,
  run: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const database = await openJournal();
  try {
    const result = await requestResult(
      run(database.transaction(storeName, mode).objectStore(storeName)),
    );
    return result;
  } finally {
    database.close();
  }
}

export function localPartKey(orderId: string, entryId: string): string {
  return `${orderId}:${entryId}`;
}

export async function saveOrderRoot(
  orderId: string,
  handle: FileSystemDirectoryHandle,
): Promise<void> {
  await transaction(ROOT_STORE, "readwrite", (store) =>
    store.put({ orderId, handle } satisfies StoredRoot),
  );
}

export async function getOrderRoot(
  orderId: string,
): Promise<FileSystemDirectoryHandle | null> {
  const stored = await transaction(ROOT_STORE, "readonly", (store) =>
    store.get(orderId),
  );
  return (stored as StoredRoot | undefined)?.handle ?? null;
}

export async function recordCommittedPart(part: CommittedPart): Promise<void> {
  await transaction(PART_STORE, "readwrite", (store) => store.put(part));
}

export async function getCommittedPart(
  orderId: string,
  entryId: string,
): Promise<CommittedPart | null> {
  const part = await transaction(PART_STORE, "readonly", (store) =>
    store.get(localPartKey(orderId, entryId)),
  );
  return (part as CommittedPart | undefined) ?? null;
}

export async function removeCommittedPart(
  orderId: string,
  entryId: string,
): Promise<void> {
  await transaction(PART_STORE, "readwrite", (store) =>
    store.delete(localPartKey(orderId, entryId)),
  );
}
