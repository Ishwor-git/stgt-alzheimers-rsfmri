import { useParams } from "react-router-dom";

/** A positive integer route parameter, or null when missing/malformed. */
export function useIdParam(name: string): number | null {
  const raw = useParams()[name];
  if (!raw || !/^\d+$/.test(raw)) return null;
  const id = Number(raw);
  return id > 0 && Number.isSafeInteger(id) ? id : null;
}
