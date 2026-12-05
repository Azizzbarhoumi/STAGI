/** Loading, empty, error and "AI unavailable" states, used on every screen. */
import type {ReactNode} from 'react';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {EmptyState as AstryxEmptyState} from '@astryxdesign/core/EmptyState';
import {Spinner} from '@astryxdesign/core/Spinner';
import {Center} from '@astryxdesign/core/Center';
import type {ApiState} from '../lib/useApi';
import {t} from '../lib/i18n';

export function Loading({label = t.common.loading}: {label?: string}) {
  return (
    <Center axis="both" padding={8}>
      <Spinner size="lg" label={label} />
    </Center>
  );
}

export function ErrorBanner({error, onRetry, title = t.common.errorTitle}: {error: Error | string; onRetry?: () => void; title?: string}) {
  return (
    <Banner
      status="error"
      title={title}
      description={typeof error === 'string' ? error : error.message}
      endContent={onRetry ? <Button label={t.common.retry} size="sm" onClick={onRetry} /> : undefined}
    />
  );
}

export function EmptyState({title, description, actions}: {title: string; description?: string; actions?: ReactNode}) {
  return <AstryxEmptyState title={title} description={description} actions={actions} />;
}

/** Shown when the backend says the AI module did not answer: the rest of the page keeps working. */
export function AiUnavailableBanner({ia}: {ia: {disponible: boolean; message?: string | null} | undefined}) {
  if (!ia || ia.disponible) return null;
  return <Banner status="warning" title={t.ai.unavailableTitle} description={ia.message || t.ai.unavailableText} />;
}

/**
 * The three states of a loaded resource: a spinner the first time, an error with "Réessayer", then the
 * content (an empty list gets `empty` when given).
 */
export function Loaded<T>({
  state,
  empty,
  children,
}: {
  state: ApiState<T>;
  empty?: {when: (data: T) => boolean; title: string; description?: string; actions?: ReactNode};
  children: (data: T) => ReactNode;
}) {
  if (state.isLoading && state.data === undefined) return <Loading />;
  if (state.error) return <ErrorBanner error={state.error} onRetry={() => void state.reload()} />;
  if (state.data === undefined) return null;
  if (empty && empty.when(state.data)) return <EmptyState title={empty.title} description={empty.description} actions={empty.actions} />;
  return <>{children(state.data)}</>;
}
