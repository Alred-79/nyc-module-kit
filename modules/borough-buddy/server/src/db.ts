import { PrismaClient } from '@prisma/client';

/**
 * A single Prisma client for the process. Hot reload (tsx watch) re-imports modules,
 * so reuse the instance via globalThis to avoid exhausting connections.
 */
const globalForPrisma = globalThis as unknown as { prisma?: PrismaClient };

export const prisma = globalForPrisma.prisma ?? new PrismaClient();


if (process.env.NODE_ENV !== 'production') globalForPrisma.prisma = prisma;
