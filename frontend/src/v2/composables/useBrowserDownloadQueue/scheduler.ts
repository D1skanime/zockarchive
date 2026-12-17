/**
 * Bounded work scheduler for download order entries.
 *
 * It deliberately releases a slot in `finally`, so a failed or cancelled
 * entry cannot leave later entries waiting behind a leaked promise.
 */
export class DownloadScheduler<T> {
  private readonly pending: T[] = [];

  private active = 0;

  private stopped = false;

  constructor(
    private readonly limit: number,
    private readonly run: (entry: T) => Promise<void>,
  ) {}

  add(entries: Iterable<T>): void {
    this.pending.push(...entries);
    this.drain();
  }

  stop(): void {
    this.stopped = true;
  }

  get idle(): boolean {
    return this.active === 0 && this.pending.length === 0;
  }

  private drain(): void {
    while (!this.stopped && this.active < Math.max(1, this.limit)) {
      const entry = this.pending.shift();
      if (entry === undefined) return;
      this.active += 1;
      void this.run(entry).finally(() => {
        this.active -= 1;
        this.drain();
      });
    }
  }
}
