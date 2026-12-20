const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {
  filterApiResults,
  summarizeStatuses,
  listCategories,
} = require('../assets/live-register-utils.js');

const payload = JSON.parse(fs.readFileSync(
  path.join(__dirname, '..', 'assets', 'api-check-2026-12-20.json'),
  'utf8',
));
const results = payload.results;
const supplemental = payload.supplemental;

test('fixture contains the complete imported live-register dataset', () => {
  assert.equal(results.length, 29);
  assert.deepEqual(summarizeStatuses(results), {
    measured: 23,
    unavailable: 2,
    configured: 3,
    not_configured: 1,
  });
});

test('supplemental repository API is present without altering the historical fixture', () => {
  assert.equal(supplemental.length, 1);
  assert.equal(supplemental[0].id, 'github_repo');
  assert.equal(supplemental[0].status, 'measured');
});

test('all filter returns every source', () => {
  assert.equal(filterApiResults(results, 'all', 'all').length, 29);
});

test('status filter returns exactly the unavailable sources', () => {
  const filtered = filterApiResults(results, 'unavailable', 'all');
  assert.equal(filtered.length, 2);
  assert.ok(filtered.every((item) => item.status === 'unavailable'));
  assert.deepEqual(filtered.map((item) => item.id), ['oepnv_rest', 'opensky']);
});

test('status filter keeps configured and not-configured states distinct', () => {
  assert.equal(filterApiResults(results, 'configured', 'all').length, 3);
  assert.equal(filterApiResults(results, 'not_configured', 'all').length, 1);
  assert.equal(filterApiResults(results, 'not_configured', 'all')[0].id, 'tankerkönig');
});

test('category filter returns only sources from the selected category', () => {
  const filtered = filterApiResults(results, 'all', 'Energie');
  assert.equal(filtered.length, 2);
  assert.ok(filtered.every((item) => item.cat === 'Energie'));
});

test('combined status and category filters are conjunctive', () => {
  const filtered = filterApiResults(results, 'measured', 'Wetter & Umwelt');
  assert.equal(filtered.length, 3);
  assert.ok(filtered.every((item) => item.status === 'measured' && item.cat === 'Wetter & Umwelt'));
});

test('unknown filter values fail closed with no matches', () => {
  assert.deepEqual(filterApiResults(results, 'does-not-exist', 'all'), []);
  assert.deepEqual(filterApiResults(results, 'all', 'does-not-exist'), []);
});

test('categories are unique and sorted for the UI select', () => {
  const categories = listCategories(results);
  assert.equal(categories.length, 10);
  assert.deepEqual(categories, [...categories].sort());
  assert.equal(new Set(categories).size, categories.length);
});
