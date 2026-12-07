import 'dotenv/config';

import { createApp } from './app';
import { prisma } from './db';

const port = Number(process.env.PORT ?? 8000);

async function main(): Promise<void> {
  await prisma.$connect();
  const app = createApp();
  app.listen(port, () => {
    console.log(`Borough Buddy server listening on http://localhost:${port}`);
  });
}

main().catch(async (error) => {
  console.error('Failed to start server', error);
  await prisma.$disconnect();
  process.exit(1);
});
