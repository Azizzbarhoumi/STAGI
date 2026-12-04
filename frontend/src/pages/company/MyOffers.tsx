import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {Table} from '@astryxdesign/core/Table';
import {AlertDialog} from '@astryxdesign/core/AlertDialog';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {offerStatus} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';
import {OfferFormDialog} from './OfferFormDialog';

type Offer = Schemas['OffreOut'];

export default function MyOffersPage() {
  const showToast = useToast();
  const {me} = useAuth();
  const offers = useApi(() => call(api.GET('/entreprise/offres')));
  const [busy, setBusy] = useState<string | null>(null);
  const [formOffer, setFormOffer] = useState<Offer | null | undefined>(undefined); // undefined = closed, null = new
  const [toDelete, setToDelete] = useState<Offer | null>(null);
  const companyStatus = me?.entreprise?.statut;
  const isValidated = companyStatus === 'validee';

  const run = async (key: string, action: () => Promise<unknown>, done: string) => {
    setBusy(key);
    try {
      await action();
      showToast({body: done});
      setToDelete(null);
      await offers.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };
  const path = (o: Offer) => ({params: {path: {offre_id: o.id}}});

  const columns = [
    {
      key: 'titre',
      header: t.company.columns.title,
      renderCell: (o: Offer) => (
        <VStack gap={0.5}>
          <Text weight="medium">{o.titre}</Text>
          {o.statut === 'signalee' && (
            <Text type="supporting" color="secondary">
              {o.motif_signalement ? t.company.flagged(o.motif_signalement) : t.company.flaggedNoReason}
            </Text>
          )}
        </VStack>
      ),
    },
    {key: 'statut', header: t.company.columns.status, renderCell: (o: Offer) => <StatusBadge status={offerStatus(o.statut)} />},
    {key: 'ville', header: t.company.columns.city},
    {key: 'duree', header: t.company.columns.duration, renderCell: (o: Offer) => t.common.months(o.duree)},
    {
      key: 'nb_candidatures',
      header: t.company.columns.applications,
      renderCell: (o: Offer) =>
        o.nb_candidatures ? (
          <Link href={`/company/offers/${o.id}/applications`}>{t.company.applicationsCount(o.nb_candidatures)}</Link>
        ) : (
          t.company.applicationsCount(0)
        ),
    },
    {key: 'date_limite', header: t.company.columns.deadline, renderCell: (o: Offer) => formatDate(o.date_limite) || t.common.none},
    {
      key: 'actions',
      header: t.common.actions,
      renderCell: (o: Offer) => (
        <HStack gap={1} wrap="wrap">
          {(o.statut === 'brouillon' || o.statut === 'fermee') && (
            <Button
              label={o.statut === 'fermee' ? t.company.reopen : t.company.publish}
              size="sm"
              variant="primary"
              isLoading={busy === `pub-${o.id}`}
              isDisabled={busy !== null || !isValidated}
              onClick={() => void run(`pub-${o.id}`, () => call(api.POST('/entreprise/offres/{offre_id}/publier', path(o))), t.company.published)}
            />
          )}
          {o.statut === 'publiee' && (
            <Button
              label={t.company.close}
              size="sm"
              isLoading={busy === `close-${o.id}`}
              isDisabled={busy !== null}
              onClick={() => void run(`close-${o.id}`, () => call(api.POST('/entreprise/offres/{offre_id}/fermer', path(o))), t.company.closed)}
            />
          )}
          {isValidated && (
            <Button label={t.company.applications} size="sm" href={`/company/offers/${o.id}/applications`} />
          )}
          <Button label={t.common.edit} size="sm" variant="ghost" isDisabled={busy !== null} onClick={() => setFormOffer(o)} />
          {!o.nb_candidatures && (
            <Button label={t.common.delete} size="sm" variant="ghost" isDisabled={busy !== null} onClick={() => setToDelete(o)} />
          )}
        </HStack>
      ),
    },
  ];

  let body;
  if (offers.isLoading && !offers.data) body = <Loading />;
  else if (offers.error) body = <ErrorBanner error={offers.error} onRetry={() => void offers.reload()} />;
  else
    body = (
      <Card padding={0}>
        <Table
          data={offers.data ?? []}
          columns={columns}
          idKey="id"
          hasHover
          verticalAlign="top"
          emptyState={
            <EmptyState
              title={t.company.emptyTitle}
              description={t.company.emptyText}
              actions={<Button label={t.company.newOffer} variant="primary" onClick={() => setFormOffer(null)} />}
            />
          }
        />
      </Card>
    );

  return (
    <VStack gap={5}>
      <PageHeader
        title={t.company.offersTitle}
        description={t.company.offersText}
        actions={<Button label={t.company.newOffer} variant="primary" onClick={() => setFormOffer(null)} />}
      />
      {companyStatus === 'en_attente' && <Banner status="warning" title={t.company.pendingTitle} description={t.company.pendingText} />}
      {companyStatus === 'rejetee' && <Banner status="error" title={t.company.rejectedTitle} />}
      {body}
      <OfferFormDialog
        offer={formOffer ?? null}
        isOpen={formOffer !== undefined}
        onOpenChange={o => !o && setFormOffer(undefined)}
        onSaved={msg => {
          showToast({body: msg});
          void offers.reload();
        }}
      />
      <AlertDialog
        isOpen={toDelete !== null}
        onOpenChange={o => !o && setToDelete(null)}
        title={t.company.deleteTitle}
        description={t.company.deleteText}
        actionLabel={t.common.delete}
        cancelLabel={t.common.cancel}
        isActionLoading={busy === 'delete'}
        onAction={() => {
          if (!toDelete) return;
          const o = toDelete;
          void run('delete', () => call(api.DELETE('/entreprise/offres/{offre_id}', path(o))), t.company.deleted);
        }}
      />
    </VStack>
  );
}
