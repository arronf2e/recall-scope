/**
 * Print the Studio demo calls for RecallScope. Does not broadcast.
 *
 *   node deploy/demo.mjs
 *
 * The bulletin is a constructed fixture. It is not a real recall.
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const fixture = readFileSync(join(root, "examples", "kettle-bulletin.txt"), "utf8");

const plan = {
  address: "PENDING",
  broadcast: false,
  constructor: {},
  pin_subject: {
    subject_id: "kettle-4b",
    brand: "Northwind Kettle",
    model: "XR-100",
    sku: "NK-4421",
    lot: "4B",
    market: "US",
    as_of: "2026-03-01",
  },
  submit_text: {
    text_id: "kettle-note",
    fixture: "examples/kettle-bulletin.txt",
    fixture_text: fixture.trim(),
    note: "Constructed. The first line labels the fixture. The second line is the bulletin sentence.",
  },
  attest_text: {
    subject_id: "kettle-4b",
    text_id: "kettle-note",
    expected: "in_scope when the stored body is the bulletin sentence",
  },
  views: [
    "config",
    "get_subject kettle-4b",
    "latest_attestation kettle-4b",
    "get_attestation 1",
    "list_subjects",
    "list_attestations kettle-4b",
  ],
};

console.log(JSON.stringify(plan, null, 2));
