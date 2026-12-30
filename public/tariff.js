// Fixed tariff in p/kWh. Hours are UK local time; every boundary falls on a half hour.
var STANDARD = 28.57, CHEAP = 15.99, HALF_HOUR = 30 * 60 * 1000;

function rateAt(d) {
  var h = d.getHours() + d.getMinutes() / 60;
  if (d.getDay() === 0 && h >= 12 && h < 14) return 0;
  if ((h >= 3 && h < 6) || (h >= 12 && h < 15) || (h >= 19.5 && h < 22.5)) return CHEAP;
  return STANDARD;
}

// The unbroken period around `d` in which the price stays the same.
function periodAt(d) {
  var rate = rateAt(d);
  var start = Math.floor(d.getTime() / HALF_HOUR) * HALF_HOUR, end = start + HALF_HOUR;
  while (rateAt(new Date(start - HALF_HOUR)) === rate) start -= HALF_HOUR;
  while (rateAt(new Date(end)) === rate) end += HALF_HOUR;
  return { start: new Date(start), end: new Date(end), rate: rate };
}
