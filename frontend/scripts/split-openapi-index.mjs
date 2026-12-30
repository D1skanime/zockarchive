import { readFileSync, readdirSync, unlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// Keep the generated public barrel bounded as the OpenAPI model set grows.
const directory = join(
  dirname(fileURLToPath(import.meta.url)),
  "../src/__generated__",
);
const indexPath = join(directory, "index.ts");
const header =
  "/* generated using openapi-typescript-codegen -- do not edit */\n/* istanbul ignore file */\n/* tslint:disable */\n/* eslint-disable */\n\n";
const indexLines = readFileSync(indexPath, "utf8").split("\n");
const lines = indexLines
  .flatMap((line) => {
    const match = line.match(/^export \* from '\.\/(model-exports-\d+)';$/);
    return match
      ? readFileSync(join(directory, `${match[1]}.ts`), "utf8").split("\n")
      : [line];
  })
  .filter((line) => line.startsWith("export "));
if (!lines.length) throw new Error("OpenAPI index has no exports");
for (const file of readdirSync(directory)) {
  if (/^model-exports-\d+\.ts$/.test(file)) unlinkSync(join(directory, file));
}
const references = [];
for (let offset = 0; offset < lines.length; offset += 300) {
  const name = `model-exports-${references.length + 1}`;
  writeFileSync(
    join(directory, `${name}.ts`),
    header + lines.slice(offset, offset + 300).join("\n") + "\n",
  );
  references.push(`export * from './${name}';`);
}
writeFileSync(indexPath, header + references.join("\n") + "\n");
