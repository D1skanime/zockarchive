import { openDB, type DBSchema, type IDBPTransaction } from "idb";

const DATABASE_NAME = "za-download-parts";
const DATABASE_VERSION = 1;
const PART_STORE = "parts";
const ROOT_STORE = "roots";
type JournalStore = typeof PART_STORE | typeof ROOT_STORE;
type JournalTransaction = IDBPTransaction<
  DownloadJournalSchema,
  JournalStore[],
  "readwrite"
>;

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

interface DownloadJournalSchema extends DBSchema {
  [PART_STORE]: {
    key: string;
    value: CommittedPart;
  };
  [ROOT_STORE]: {
    key: string;
    value: StoredRoot;
  };
}

const journal = openDB<DownloadJournalSchema>(DATABASE_NAME, DATABASE_VERSION, {
  upgrade(database) {
    if (!database.objectStoreNames.contains(PART_STORE)) {
      database.createObjectStore(PART_STORE, { keyPath: "key" });
    }
    if (!database.objectStoreNames.contains(ROOT_STORE)) {
      database.createObjectStore(ROOT_STORE, { keyPath: "orderId" });
    }
  },
});

/**
 * Awaiting tx.done is the durable browser boundary. A successful put request
 * alone can still be rolled back when IndexedDB aborts the transaction.
 */
async function writeJournal<Value>(
  storeName: JournalStore,
  write: (transaction: JournalTransaction) => Promise<Value>,
): Promise<Value> {
  const database = await journal;
  const transaction = database.transaction([storeName], "readwrite");
  try {
    const result = await write(transaction);
    await transaction.done;
    return result;
  } catch (error) {
    transaction.abort();
    try {
      await transaction.done;
    } catch {
      // Preserve the original request or abort cause for the queue.
    }
    throw error;
  }
}

export function localPartKey(orderId: string, entryId: string): string {
  return `${orderId}:${entryId}`;
}

export async function saveOrderRoot(
  orderId: string,
  handle: FileSystemDirectoryHandle,
): Promise<void> {
  await writeJournal(ROOT_STORE, (transaction) =>
    transaction
      .objectStore(ROOT_STORE)
      .put({ orderId, handle } satisfies StoredRoot),
  );
}

export async function getOrderRoot(
  orderId: string,
): Promise<FileSystemDirectoryHandle | null> {
  const database = await journal;
  const stored = await database.get(ROOT_STORE, orderId);
  return stored?.handle ?? null;
}

export async function recordCommittedPart(part: CommittedPart): Promise<void> {
  await writeJournal(PART_STORE, (transaction) =>
    transaction.objectStore(PART_STORE).put(part),
  );
}

export async function getCommittedPart(
  orderId: string,
  entryId: string,
): Promise<CommittedPart | null> {
  const database = await journal;
  return (
    (await database.get(PART_STORE, localPartKey(orderId, entryId))) ?? null
  );
}

export async function removeCommittedPart(
  orderId: string,
  entryId: string,
): Promise<void> {
  await writeJournal(PART_STORE, (transaction) =>
    transaction.objectStore(PART_STORE).delete(localPartKey(orderId, entryId)),
  );
}
