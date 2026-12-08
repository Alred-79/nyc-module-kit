// Seeds the demo residents only when the database has no users yet, so a hosted
// server gets demo data on its first start and keeps real data on every restart.
import 'dotenv/config';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';

import { PrismaClient } from '@prisma/client';

async function main(): Promise<void> {
  const prisma = new PrismaClient();
  const users = await prisma.user.count();
  await prisma.$disconnect();
  if (users > 0) {
    console.info(`Database already has ${users} users; skipping demo seed.`);
    return;
  }
  const prismaDir = join(__dirname, '..', 'prisma');
  for (const script of ['seed.ts', 'seed-neighbours.ts']) {
    execFileSync('tsx', [join(prismaDir, script)], { stdio: 'inherit' });
  }
}

main().catch((error) => {
  console.error('Seed check failed', error);
  process.exit(1);
});
