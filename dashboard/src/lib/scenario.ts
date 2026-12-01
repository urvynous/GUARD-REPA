export function defaultEmissionKgPerLiter(
  kgCo2PerTj: number,
  mjPerKg: number,
  densityKgPerL: number,
): number {
  return (kgCo2PerTj * mjPerKg * densityKgPerL) / 1_000_000;
}

export function hypotheticalCost(
  hoursShifted: number,
  rigsPerDay: number,
  usdPerDay: number,
  rate: number,
): number {
  return (hoursShifted / 24) * rigsPerDay * usdPerDay * rate;
}

export function hypotheticalDieselAndCo2(
  hoursShifted: number,
  dieselIdleLph: number,
  dieselWorkLph: number,
  kgCo2PerL: number,
): { litersDelta: number; co2KgDelta: number } {
  const deltaLph = Math.max(0, dieselIdleLph - dieselWorkLph);
  const litersDelta = hoursShifted * deltaLph;
  return {
    litersDelta,
    co2KgDelta: litersDelta * kgCo2PerL,
  };
}

export function falseAlarmCostRp(
  falseAlarmsCount: number,
  minutesPerReview: number,
  rigUsdPerDay: number,
  exchangeRpPerUsd: number,
): number {
  const hours = (falseAlarmsCount * minutesPerReview) / 60;
  return (hours / 24) * rigUsdPerDay * exchangeRpPerUsd;
}

export function breakevenCapturePct(
  falseAlarmsPerWeek: number,
  minutesPerReview: number,
  totalNptHoursPerWeek: number,
): number {
  if (totalNptHoursPerWeek <= 0) return 100;
  const reviewHours = (falseAlarmsPerWeek * minutesPerReview) / 60;
  return Math.min(100, Number(((reviewHours / totalNptHoursPerWeek) * 100).toFixed(2)));
}
