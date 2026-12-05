/** CU16 Répondre à une proposition de PFE. */
import {VStack} from '@astryxdesign/core/VStack';
import {api, call} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ProposalCard} from '../../components/ProposalCard';
import {Loaded} from '../../components/States';

export default function PropositionsPage() {
  const list = useApi(() => call(api.GET('/etudiant/propositions')));
  return (
    <VStack gap={5}>
      <PageHeader title={t.proposals.title} description={t.proposals.text} />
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
