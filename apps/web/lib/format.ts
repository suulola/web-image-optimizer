export function formatBytes(bytes: number): string {
  const mib = bytes / 1024 / 1024;
  if (Math.abs(mib - Math.round(mib)) < 0.05) {
    return `${Math.round(mib)} MB`;
  }
  return `${mib.toFixed(1)} MB`;
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat("en-US").format(value);
}
