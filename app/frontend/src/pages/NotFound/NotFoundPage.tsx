import { ButtonLink, EmptyState, PageHeader } from "@/components";
import { routes } from "@/config/app";
import { text } from "@/config/text";

export function NotFoundPage() {
  const t = text.notFound;
  return (
    <>
      <PageHeader title={t.title} />
      <EmptyState
        title={t.description}
        action={<ButtonLink to={routes.overview}>{t.action}</ButtonLink>}
      />
    </>
  );
}
