/** A failed API call: `message` is safe to show, `status` is null for network failures. */
export class ApiError extends Error {
  readonly status: number | null;
  readonly detail: unknown;

  constructor(status: number | null, message: string, detail?: unknown, options?: ErrorOptions) {
    super(message, options);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }

  /** 4xx: the request itself is wrong, so retrying cannot help. */
  get isClientError(): boolean {
    return this.status !== null && this.status >= 400 && this.status < 500;
  }
}
