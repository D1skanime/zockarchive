/** A filename tag is presented as a hint, never as a learned matching rule. */
export function filenameRegion(fileName: string): string | null {
  const tags = [...fileName.matchAll(/\(([^()]*)\)/g)].map((match) => match[1]);
  const regions =
    /^(germany|deutschland|europe|usa|world|japan|france|italy|spain|australia|uk|united kingdom|canada)$/i;
  return tags.find((tag) => regions.test(tag)) ?? null;
}

export function filenameSuffix(fileName: string): string | null {
  const withoutExtension = fileName.replace(/\.[a-z0-9]{1,8}$/i, "");
  const match = withoutExtension.match(/\([^()]+\)\s*([^()[\]]+)$/);
  return match?.[1]?.trim() || null;
}

/** Display hint only; never used as a provider query or training input. */
export function reviewTitle(name: string, fileName: string): string {
  const region = filenameRegion(fileName);
  if (name !== fileName || !region) return name;
  return fileName.slice(0, fileName.indexOf(`(${region})`)).trim() || name;
}
