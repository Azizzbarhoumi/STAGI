/** CU42 Consulter ses offres, with CU44 Publier ou suspendre, CU47 Clôturer and CU46 Supprimer (a draft). */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {api, call, type Schemas} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi, useRun} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {offreStatut} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {Loaded} from '../../components/States';
import {OffreFormDialog} from './OffreForm';

type Offre = Schemas['OffreOut'];

export default function MesOffresPage() {
  const {me} = useAuth();
  const offres = useApi(() => call(api.GET('/organisme/offres')));
  const {run, isPending} = useRun();
  const [editing, setEditing] = useState<Offre | null | undefined>(undefined);
  const [closing, setClosing] = useState<Offre | null>(null);
  const [deleting, setDeleting] = useState<Offre | null>(null);
  const org = me?.organisme;
  const path = (o: Offre) => ({params: {path: {offre_id: o.id}}});
  const act = async (key: string, action: () => Promise<unknown>, msg: string) => {
    await run(key, action, msg);
    await offres.reload();
  };

  const columns = [
    {
      key: 'titre',
      header: t.org.columns.title,
      renderCell: (o: Offre) => (
        <VStack gap={0.5}>
          <Text weight="semibold">{o.titre}</Text>
          <Text type="supporting" color="secondary">
            {[o.ville, o.duree ? t.common.months(o.duree) : null].filter(Boolean).join(' · ')}
          </Text>
        </VStack>
      ),
    },
    {key: 'statut', header: t.org.columns.status, renderCell: (o: Offre) => <StatusBadge status={offreStatut(o.statut)} />},
    {key: 'limite', header: t.org.columns.deadline, renderCell: (o: Offre) => formatDate(o.date_limite)},
    {
      key: 'cands',
      header: t.org.columns.applications,
      renderCell: (o: Offre) =>
        o.statut === 'BROUILLON' ? (
          <Text color="secondary">–</Text>
        ) : (
          <VStack gap={0.5}>
            <Link href={`/organisme/offres/${o.id}/candidatures`} weight="semibold">
              {t.org.count(o.nb_candidatures ?? 0)}
            </Link>
            <Link href={`/organisme/offres/${o.id}/recommandes`}>{t.org.recommended}</Link>
          </VStack>
        ),
    },
    {
      key: 'actions',
      header: t.org.columns.actions,
      renderCell: (o: Offre) => {
        const a = o.actions_possibles ?? [];
        return (
          <HStack gap={1} wrap="wrap">
            {a.includes('modifier') && <Button label={t.common.edit} size="sm" variant="ghost" onClick={() => setEditing(o)} />}
            {a.includes('publier') && (
              <Button
                label={t.org.publish}
                size="sm"
                variant="primary"
                isLoading={isPending(`p${o.id}`)}
                isDisabled={org?.statut !== 'VERIFIE'}
                onClick={() => void act(`p${o.id}`, () => call(api.POST('/organisme/offres/{offre_id}/publier', path(o))), t.org.published)}
              />
            )}
            {a.includes('suspendre') && (
              <Button
                label={t.org.suspend}
                size="sm"
                isLoading={isPending(`s${o.id}`)}
                onClick={() => void act(`s${o.id}`, () => call(api.POST('/organisme/offres/{offre_id}/suspendre', path(o))), t.org.suspended)}
              />
            )}
            {a.includes('cloturer') && <Button label={t.org.close} size="sm" variant="secondary" onClick={() => setClosing(o)} />}
            {o.statut === 'BROUILLON' && <Button label={t.common.delete} size="sm" variant="ghost" onClick={() => setDeleting(o)} />}
          </HStack>
        );
      },
    },
  ];

  return (
    <VStack gap={5}>
      <PageHeader title={t.org.offersTitle} description={t.org.offersText} actions={<Button label={t.org.newOffer} variant="primary" onClick={() => setEditing(null)} />} />
      {org?.statut === 'EN_ATTENTE_VERIFICATION' && <Banner status="warning" title={t.org.notVerified} description={t.org.notVerifiedText} />}
      {org?.statut === 'REFUSE' && <Banner status="error" title={t.org.refused} description={org.motif_refus ?? undefined} />}
      <Loaded state={offres} empty={{when: d => !d.length, title: t.org.noneTitle, description: t.org.noneText}}>
        {rows => (
          <Card padding={0}>
            <ResponsiveTable data={rows} columns={columns} idKey="id" />
          </Card>
        )}
      </Loaded>
      <OffreFormDialog offre={editing ?? null} isOpen={editing !== undefined} onClose={() => setEditing(undefined)} onSaved={() => void offres.reload()} />
      <ConfirmDialog
        isOpen={!!closing}
        title={t.org.closeTitle}
        text={t.org.closeText}
        actionLabel={t.org.close}
        isPending={isPending('close')}
        onCancel={() => setClosing(null)}
        onConfirm={async () => {
          if (closing) await act('close', () => call(api.POST('/organisme/offres/{offre_id}/cloturer', path(closing))), t.org.closed);
          setClosing(null);
        }}
      />
      <ConfirmDialog
        isOpen={!!deleting}
        title={t.org.deleteDraft}
        actionLabel={t.common.delete}
        isPending={isPending('delete')}
        onCancel={() => setDeleting(null)}
        onConfirm={async () => {
          if (deleting) await act('delete', () => call(api.DELETE('/organisme/offres/{offre_id}', path(deleting))), t.org.deleted);
          setDeleting(null);
        }}
      />
    </VStack>
  );
}
