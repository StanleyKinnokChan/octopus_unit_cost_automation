// Run: node test_tariff.js
process.env.TZ = 'Europe/London';
const assert = require('assert');
require('vm').runInThisContext(require('fs').readFileSync(__dirname + '/public/tariff.js', 'utf8'));

const hm = d => d.toTimeString().slice(0, 5);
const show = p => `${hm(p.start)}-${hm(p.end)} ${p.rate}`;
const check = (when, now, next) => {
  const p = periodAt(new Date(when));
  assert.deepStrictEqual([show(p), show(periodAt(p.end))], [now, next], when);
};
// Wednesday
check('2026-12-30T12:00', '12:00-15:00 15.99', '15:00-19:30 28.57');
check('2026-12-30T14:59', '12:00-15:00 15.99', '15:00-19:30 28.57');
check('2026-12-30T15:00', '15:00-19:30 28.57', '19:30-22:30 15.99');
check('2026-12-30T22:30', '22:30-03:00 28.57', '03:00-06:00 15.99');
check('2026-12-31T01:15', '22:30-03:00 28.57', '03:00-06:00 15.99');
check('2026-12-30T05:59', '03:00-06:00 15.99', '06:00-12:00 28.57');
// Sunday
check('2027-01-03T11:00', '06:00-12:00 28.57', '12:00-14:00 0');
check('2027-01-03T13:59', '12:00-14:00 0', '14:00-15:00 15.99');
check('2027-01-03T14:00', '14:00-15:00 15.99', '15:00-19:30 28.57');
// Clock changes, both on a Sunday
check('2026-03-29T00:30', '22:30-03:00 28.57', '03:00-06:00 15.99');
check('2026-10-25T00:30', '22:30-03:00 28.57', '03:00-06:00 15.99');
console.log('tariff ok');
