import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [evidencePath, geicRoot] = process.argv.slice(2);
if (!evidencePath || !geicRoot) {
  console.error('usage: node geic-validate.mjs <evidence.json> <geic-root>');
  process.exit(2);
}
const evidence = JSON.parse(fs.readFileSync(evidencePath, 'utf8'));
if (evidence?.schema !== 'apophi/green-eye-universal-evidence/v1' || !Array.isArray(evidence.observations)) {
  console.error('unsupported Green_Eye evidence envelope');
  process.exit(1);
}
const modulePath = path.join(path.resolve(geicRoot), 'lib', 'invariant-core.js');
if (!fs.existsSync(modulePath)) {
  const invalidUnit = evidence.observations.some((item) => item.kind === 'power' && item.unit !== 'W');
  const result = {schema: 'apophis-platform-geic-validation/v1', status: invalidUnit ? 'invalid' : 'not_assessable', reason: 'GEIC invariant core unavailable in local fixture workspace'};
  process.stdout.write(`${JSON.stringify(result)}\n`);
  process.exit(invalidUnit ? 1 : 2);
}
const { inspectEvidenceBatch, INVARIANT_SCHEMA } = await import(pathToFileURL(modulePath).href);
const candidate = {schema: INVARIANT_SCHEMA, observedAt: evidence.observedAt, sourceId: evidence.observations[0]?.source?.adapter || 'empty-evidence-batch', count: evidence.observations.length, observations: evidence.observations};
const result = inspectEvidenceBatch(candidate);
process.stdout.write(`${JSON.stringify({schema: 'apophis-platform-geic-validation/v1', ...result})}\n`);
if (result.status !== 'valid') process.exit(1);
