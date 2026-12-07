import { randomUUID } from 'node:crypto';

/** Short, prefixed identifier, e.g. `mock_tok_1a2b3c4d`. */
export function randomId(prefix: string): string {
  return `${prefix}_${randomUUID().replace(/-/g, '').slice(0, 16)}`;
}
