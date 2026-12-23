/**
 * Shared finite-number validation and formatting utilities.
 * Prevents TypeError on null/undefined/NaN/string values when calling .toFixed().
 */

export function toFiniteNumber(value: unknown): number | null {
  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : null
  }
  if (typeof value === 'string' && value.trim() !== '') {
    const parsed = Number(value)
    return Number.isFinite(parsed) ? parsed : null
  }
  return null
}

export function formatFixed(value: unknown, decimals = 2, fallback = 'N/A'): string {
  const num = toFiniteNumber(value)
  return num !== null ? num.toFixed(decimals) : fallback
}

export function formatPercent(
  value: unknown,
  decimals = 2,
  fallback = 'N/A',
  scaleFromUnit = false
): string {
  const num = toFiniteNumber(value)
  if (num === null) return fallback
  const scaled = scaleFromUnit ? num * 100 : num
  return Number.isFinite(scaled) ? `${scaled.toFixed(decimals)}%` : fallback
}

export function formatRounded(value: unknown, fallback = 'N/A'): string {
  const num = toFiniteNumber(value)
  return num !== null ? String(Math.round(num)) : fallback
}
