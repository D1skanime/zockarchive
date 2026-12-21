import { describe, expect, it } from "vitest";
import type {
  DownloadManifestPlanEntrySchema,
  DownloadOrderResponse,
} from "@/__generated__";
import { orderEntryForPlan } from "./orderEntryMapping";

const firstPlanEntry = {
  entry_id: "11111111-1111-4111-8111-111111111111",
  member_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  ordinal: 0,
  kind: "original_companion",
  destination: "Diablo IV.nfo",
  source_version_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  byte_offset: 0,
  byte_length: 460,
  evidence_sha256: null,
  evidence_block_start: null,
  evidence_block_end: null,
  download:
    "/api/download-manifests/cccccccc-cccc-4ccc-8ccc-cccccccccccc/files/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
} satisfies DownloadManifestPlanEntrySchema;

const secondPlanEntry = {
  ...firstPlanEntry,
  entry_id: "22222222-2222-4222-8222-222222222222",
  member_id: "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
  ordinal: 1,
  destination: "Diablo IV.iso",
  byte_length: 33,
} satisfies DownloadManifestPlanEntrySchema;

function orderFor(
  ...planEntries: DownloadManifestPlanEntrySchema[]
): DownloadOrderResponse {
  return {
    id: "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
    manifest_id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
    rom_id: 25,
    rom_name: "Diablo IV",
    platform_name: "PC",
    mode: "standard",
    status: "active",
    entries: planEntries.map((entry, index) => ({
      id: `order-entry-${index}`,
      plan_entry_id: entry.entry_id,
      ordinal: entry.ordinal,
      destination: entry.destination,
      download_category: "main_game",
      kind: entry.kind,
      part_ordinal: null,
      part_count: null,
      expected_bytes: entry.byte_length,
      status: "queued",
      observed_bytes: 0,
      durable_bytes: 0,
      verified_bytes: 0,
      error_code: null,
      attempts: [],
    })),
  };
}

describe("orderEntryForPlan", () => {
  it("ordnet eine einzelne Originaldatei über ihre öffentliche Planeintrags-ID zu", () => {
    const entry = orderEntryForPlan(orderFor(firstPlanEntry), firstPlanEntry);

    expect(entry.id).toBe("order-entry-0");
    expect(entry.plan_entry_id).toBe(firstPlanEntry.entry_id);
    expect(entry.expected_bytes).toBe(460);
  });

  it("ordnet bei mehreren ausgewählten Originaldateien jeweils den richtigen Auftrag zu", () => {
    const order = orderFor(firstPlanEntry, secondPlanEntry);

    expect(orderEntryForPlan(order, firstPlanEntry).id).toBe("order-entry-0");
    expect(orderEntryForPlan(order, secondPlanEntry).id).toBe("order-entry-1");
  });

  it("lehnt interne oder unbekannte IDs ab, statt über Namen oder Position zu raten", () => {
    const order = orderFor(firstPlanEntry);
    order.entries[0].plan_entry_id = "17";

    expect(() => orderEntryForPlan(order, firstPlanEntry)).toThrow(
      "download_order_entry_missing_from_order",
    );
  });
});
