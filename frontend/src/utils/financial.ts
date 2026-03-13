export type CurrencyUnit = "raw" | "thousand" | "million" | "billion";

const UNIT_FACTORS: Record<CurrencyUnit, number> = {
  raw: 1,
  thousand: 1_000,
  million: 1_000_000,
  billion: 1_000_000_000,
};

export function normalizeCurrencyUnit(
  value: number,
  fromUnit: CurrencyUnit = "raw",
  toUnit: CurrencyUnit = "raw"
): number {
  if (!Number.isFinite(value)) {
    return 0;
  }
  const rawValue = value * UNIT_FACTORS[fromUnit];
  return rawValue / UNIT_FACTORS[toUnit];
}

export function formatCurrencyMillions(value: number, decimals = 1): string {
  const normalized = normalizeCurrencyUnit(value, "raw", "million");
  return `$${normalized.toFixed(decimals)}M`;
}

export function formatCurrencyAuto(value: number, decimals = 1): string {
  if (!Number.isFinite(value)) {
    return "$0";
  }

  const absValue = Math.abs(value);
  if (absValue >= 1_000_000_000) {
    return `$${normalizeCurrencyUnit(value, "raw", "billion").toFixed(decimals)}B`;
  }
  if (absValue >= 1_000_000) {
    return `$${normalizeCurrencyUnit(value, "raw", "million").toFixed(decimals)}M`;
  }
  if (absValue >= 1_000) {
    return `$${normalizeCurrencyUnit(value, "raw", "thousand").toFixed(decimals)}K`;
  }

  return `$${value.toFixed(decimals)}`;
}

export function formatInteger(value: number): string {
  if (!Number.isFinite(value)) {
    return "0";
  }
  return Math.round(value).toLocaleString();
}

export function formatPercent(value: number, decimals = 1): string {
  if (!Number.isFinite(value)) {
    return `0.${"0".repeat(Math.max(decimals - 1, 0))}%`;
  }
  return `${value.toFixed(decimals)}%`;
}
