// Rules without database, clock or network: the easiest part to test, and the part that costs money when it is wrong.
export const FEE_CENTS_A_DAY = 50, FREE_DAYS = 1, MOST_CENTS = 1000;

/** Days are "2027-03-05" texts. Gives whole cents. */
export function lateFee(due, returned) {
  const late = Math.round((Date.parse(returned) - Date.parse(due)) / 86_400_000);
  if (Number.isNaN(late)) throw new Error("a day must look like 2027-03-05");
  return Math.min(Math.max(0, late - FREE_DAYS) * FEE_CENTS_A_DAY, MOST_CENTS);
}

export const plusDays = (day, n) => new Date(Date.parse(day) + n * 86_400_000).toISOString().slice(0, 10);
