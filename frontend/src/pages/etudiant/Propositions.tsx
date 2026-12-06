/**
 * The student's proposals, two tabs kept in the URL (?onglet=pfe):
 * - Invitations à postuler: CU41 Consulter une proposition (the offer, the organisme, my score) and CU16 Répondre:
 *   accept by applying (CU13, admissibility CU33 included) or decline (the organisme is notified);
 * - Propositions de PFE: CU41 and CU16 for the PFE subject sent after an accepted application.
 */
import {useState} from 'react';
import {useSearchParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {TabList, Tab} from '@astryxdesign/core/TabList';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {niveauMatching, propositionStatut} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ProposalCard} from '../../components/ProposalCard';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreHero} from '../../components/ScoreGauge';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {Loaded} from '../../components/States';

type Onglet = 'invitations' | 'pfe';

export default function PropositionsPage() {
  const [params, setParams] = useSearchParams();
  const tab: Onglet = params.get('onglet') === 'pfe' ? 'pfe' : 'invitations';
  return (
    <VStack gap={5}>
      <PageHeader title={t.invitations.pageTitle} description={t.invitations.pageText} />
      <TabList value={tab} onChange={v => setParams(v === 'pfe' ? {onglet: 'pfe'} : {}, {replace: true})} hasDivider role="tablist">
        <Tab value="invitations" label={t.invitations.tabInvitations} />
        <Tab value="pfe" label={t.invitations.tabProposals} />
      </TabList>
      {tab === 'invitations' ? <Invitations /> : <PfeProposals />}
    </VStack>
  );
}

function PfeProposals() {
  const list = useApi(() => call(api.GET('/etudiant/propositions')));
  return (
    <VStack gap={3}>
      <Text color="secondary">{t.proposals.text}</Text>
      <Loaded state={list} empty={{when: d => !d.length, title: t.proposals.noneTitle, description: t.proposals.noneText}}>
        {rows => (
          <VStack gap={4}>
            {rows.map(p => (
              <ProposalCard key={p.id} p={p} showOffer onChanged={() => void list.reload()} />
            ))}
          </VStack>
        )}
      </Loaded>
    </VStack>
  );
}

type Invitation = Schemas['InvitationOut'];

function Invitations() {
  const list = useApi(() => call(api.GET('/etudiant/invitations')));
  const {run, isPending} = useRun();
  const [declining, setDeclining] = useState<Invitation | null>(null);
  const decline = async (inv: Invitation) => {
    const ok = await run('decline', () => call(api.POST('/etudiant/invitations/{inv_id}/decliner', {params: {path: {inv_id: inv.id}}})), t.invitations.declined);
    setDeclining(null);
    if (ok) await list.reload();
  };
  return (
    <VStack gap={3}>
      <Text color="secondary">{t.invitations.text}</Text>
      <Loaded state={list} empty={{when: d => !d.length, title: t.invitations.noneTitle, description: t.invitations.noneText}}>
        {rows => (
          <VStack gap={4}>
            {rows.map(inv => (
              <Card key={inv.id}>
                <VStack gap={3}>
                  <HStack gap={4} justify="between" vAlign="start" wrap="wrap">
                    <VStack gap={1}>
                      <HStack gap={2} vAlign="center" wrap="wrap">
                        <Heading level={2}>{inv.offre.titre}</Heading>
                        <StatusBadge status={propositionStatut(inv.statut)} />
                      </HStack>
                      <Text color="secondary">{[inv.offre.organisme.raison_sociale, inv.offre.ville, inv.offre.domaine].filter(Boolean).join(' · ')}</Text>
                    </VStack>
                    {inv.score != null && <ScoreHero label={t.invitations.yourMatch} score={inv.score} level={niveauMatching(inv.score)} size="md" />}
                  </HStack>
                  <Text display="block">{inv.message || t.invitations.defaultMessage(inv.offre.organisme.raison_sociale, inv.offre.titre)}</Text>
                  <Text type="supporting" color="secondary">
                    {inv.date_reponse ? t.proposals.answered(formatDateTime(inv.date_reponse)) : t.proposals.expires(formatDateTime(inv.date_expiration))}
                  </Text>
                  <HStack gap={2} justify="end" wrap="wrap">
                    {inv.candidature_id ? (
                      <Button label={t.invitations.seeApplication} href={`/etudiant/candidatures/${inv.candidature_id}`} />
                    ) : inv.statut === 'ENVOYEE' ? (
                      <>
                        <Button label={t.invitations.decline} variant="secondary" onClick={() => setDeclining(inv)} />
                        <Button label={t.invitations.accept} variant="primary" href={`/etudiant/offres/${inv.offre.id}`} />
                      </>
                    ) : (
                      <Button label={t.offers.view} variant="secondary" href={`/etudiant/offres/${inv.offre.id}`} />
                    )}
                  </HStack>
                </VStack>
              </Card>
            ))}
          </VStack>
        )}
      </Loaded>
      <ConfirmDialog
        isOpen={!!declining}
        title={t.invitations.declineTitle}
        text={t.invitations.declineText}
        actionLabel={t.invitations.decline}
        isPending={isPending('decline')}
        onCancel={() => setDeclining(null)}
        onConfirm={() => declining && void decline(declining)}
      />
    </VStack>
  );
}
