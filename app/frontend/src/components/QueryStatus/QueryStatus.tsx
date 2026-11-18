import type { ReactNode } from "react";

import { text } from "@/config/text";

import { Banner } from "../Banner/Banner";
import { Button } from "../Button/Button";
import { Spinner } from "../Spinner/Spinner";

interface QueryLike<T> {
  data: T | undefined;
  error: Error | null;
  refetch: () => unknown;
}

interface QueryStatusProps<T> {
  query: QueryLike<T>;
  /** Title of the error banner, e.g. what failed to load. */
  errorTitle?: ReactNode;
  children: (data: T) => ReactNode;
}

/** Loading spinner, error banner with retry, or the content for the loaded data. */
export function QueryStatus<T>({ query, errorTitle, children }: QueryStatusProps<T>) {
  if (query.error) {
    return (
      <Banner tone="error" title={errorTitle}>
        <p>{query.error.message}</p>
        <Button variant="secondary" size="sm" onClick={() => void query.refetch()}>
          {text.common.retry}
        </Button>
      </Banner>
    );
  }
  if (query.data === undefined) return <Spinner />;
  return <>{children(query.data)}</>;
}
