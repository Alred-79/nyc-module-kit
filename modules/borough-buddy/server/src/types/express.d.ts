import type { UserWithInterests } from '../projections';

declare global {
  namespace Express {
    interface Request {
      user?: UserWithInterests;
      token?: string;
    }
  }
}

export {};
