import type { NextFunction, Request, Response } from 'express';

/** HTTP error carrying a status and a user-safe message (RFC 7807 `detail`). */
export class HttpError extends Error {
  readonly status: number;

  constructor(status: number, message?: string) {
    super(message ?? defaultDetail(status));
    this.name = 'HttpError';
    this.status = status;
  }
}

function defaultDetail(status: number): string {
  if (status === 400 || status === 422) return 'That request could not be processed.';
  if (status === 401 || status === 403) return 'Please sign in again.';
  if (status === 404) return 'We could not find that.';
  if (status === 409) return 'That action conflicts with the current state.';
  return 'Something went wrong. Please try again.';
}

export const badRequest = (message?: string) => new HttpError(422, message);
export const unauthorized = (message?: string) => new HttpError(401, message);
export const notFound = (message?: string) => new HttpError(404, message);
export const conflict = (message?: string) => new HttpError(409, message);
export const badGateway = (message?: string) => new HttpError(502, message);
export const serviceUnavailable = (message?: string) => new HttpError(503, message);

/** Wraps async route handlers so thrown/rejected errors reach the error middleware. */
export function asyncHandler(
  fn: (req: Request, res: Response, next: NextFunction) => Promise<unknown>,
) {
  return (req: Request, res: Response, next: NextFunction) => {
    Promise.resolve(fn(req, res, next)).catch(next);
  };
}

export function errorHandler(
  error: unknown,
  _req: Request,
  res: Response,
  _next: NextFunction,
): void {
  if (error instanceof HttpError) {
    res.status(error.status).json({ title: titleFor(error.status), detail: error.message });
    return;
  }
  console.error('Unhandled request error', error);
  res.status(500).json({ title: 'Internal Server Error', detail: defaultDetail(500) });
}

function titleFor(status: number): string {
  switch (status) {
    case 400:
      return 'Bad Request';
    case 401:
      return 'Unauthorized';
    case 403:
      return 'Forbidden';
    case 404:
      return 'Not Found';
    case 409:
      return 'Conflict';
    case 422:
      return 'Unprocessable Entity';
    case 502:
      return 'Bad Gateway';
    case 503:
      return 'Service Unavailable';
    default:
      return 'Internal Server Error';
  }
}
