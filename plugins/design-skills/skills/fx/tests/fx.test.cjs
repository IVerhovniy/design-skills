// Логика эффектов fx без браузера: node --test tests/
const test = require('node:test'), assert = require('node:assert/strict');
const {levelTable} = require('../lib/fx-liquid.js');
const {queue, active} = require('../lib/fx-wave.js');
const {arc} = require('../lib/fx-glide.js');
const {pieces} = require('../lib/fx-rise.js');

const near = (a, b, eps, msg) => assert.ok(Math.abs(a - b) <= eps, `${msg}: ${a} vs ${b}`);

test('liquid: in a rectangle the level is the fill', () => {
  const level = levelTable(Array(100).fill(40));
  for (const f of [0, 0.25, 0.5, 0.9, 1]) near(level(f), f, 1e-9, `fill ${f}`);
});

test('liquid: wide at the bottom, half of it is well below half the height', () => {
  const n = 1000, level = levelTable(Array.from({length: n}, (_, y) => y + 1));   // a triangle, apex up
  near(level(0.5), 1 - Math.SQRT1_2, 0.002, 'half the area');                     // the surface where the area above is a half
});

test('liquid: empty rows around the shape and inside it do not count', () => {
  const rows = [0, 0, 10, 10, 0, 10, 10, 0, 0];                                    // ink rows 2..6, a gap at 4
  const level = levelTable(rows);
  near(level(0), 0, 1e-9, 'empty');
  near(level(1), 1, 1e-9, 'full');
  near(level(0.5), 2 / 5, 1e-9, 'half: the two bottom rows of five');
  assert.ok(Number.isFinite(level(0.5)));
});

test('liquid: fill outside 0–1 is clamped', () => {
  const level = levelTable([5, 5, 5, 5]);
  assert.equal(level(-1), 0); assert.equal(level(2), 1);
});

test('wave: a wave waits until the previous one has settled', () => {
  const runs = [], len = {small: 1.5, big: 2};
  assert.equal(queue(runs, 1, 'small', len), 1);
  assert.equal(queue(runs, 1.2, 'big', len), 2.5);                                 // asked at 1.2, the first ends at 2.5
  assert.equal(queue(runs, 9, 'small', len), 9);                                   // nothing on: starts when asked
});

test('wave: the wave on at a moment and how far it has run', () => {
  const runs = [], len = {small: 2};
  queue(runs, 1, 'small', len);
  assert.equal(active(runs, len, 0.5), null);
  assert.deepEqual(active(runs, len, 1.5), {kind: 'small', u: 0.25});
  assert.equal(active(runs, len, 3), null);                                        // settled: off at its end
});

test('glide: starts at a and lands exactly on b', () => {
  const a = {x: 10, y: 300}, p = {x: 40, y: 100}, b = {x: 200, y: 80};
  assert.deepEqual([arc(a, p, b, 0).x, arc(a, p, b, 0).y], [10, 300]);
  assert.deepEqual([arc(a, p, b, 1).x, arc(a, p, b, 1).y], [200, 80]);
});

test('glide: the velocity is the derivative of the path', () => {
  const a = {x: 0, y: 0}, p = {x: 50, y: -80}, b = {x: 120, y: 40}, u = 0.37, h = 1e-6;
  const v = arc(a, p, b, u), f = arc(a, p, b, u + h);
  near(v.vx, (f.x - v.x) / h, 1e-3, 'vx'); near(v.vy, (f.y - v.y) / h, 1e-3, 'vy');
});

test('rise: letters, spaces apart, a joined emoji stays one letter', () => {
  const ps = pieces('Hi, 👩‍💻 ok');
  assert.deepEqual(ps, [{word: ['H', 'i', ',']}, {space: ' '}, {word: ['👩‍💻']}, {space: ' '}, {word: ['o', 'k']}]);
});

test('rise: Cyrillic with a combining accent stays one letter', () => {
  assert.deepEqual(pieces('за́мок'), [{word: ['з', 'а́', 'м', 'о', 'к']}]);
});
