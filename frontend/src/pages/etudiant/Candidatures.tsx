/** CU14 Gérer ses candidatures: the list and the status of each, with its history. */
import {VStack} from '@astryxdesign/core/VStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {candidatureStatut, niveauMatching} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreCell} from '../../components/ScoreGauge';
import {Loaded} from '../../components/States';

type Row = Schemas['CandidatureEtudiantOut'];

export default function CandidaturesPage() {
  const apps = useApi(() => call(api.GET('/etudiant/candidatures')));
  const columns = [
    {
      key: 'offre',
      header: t.applications.offer,
      renderCell: (c: Row) => (
        <VStack gap={0.5}>
          <Link href={`/etudiant/candidatures/${c.id}`} weight="semibold">
            {c.offre.titre}
          </Link>
          <Text type="supporting" color="secondary">
            {c.offre.organisme.raison_sociale}
          </Text>
        </VStack>
      ),
    },
    {key: 'score', header: t.applications.score, renderCell: (c: Row) => <ScoreCell score={c.score_matching} level={niveauMatching(c.score_matching)} />},
    {key: 'statut', header: t.applications.status, renderCell: (c: Row) => <StatusBadge status={candidatureStatut(c.statut)} />},
    {key: 'date', header: t.applications.sent, renderCell: (c: Row) => formatDateTime(c.date_depot)},
    {key: 'open', header: '', renderCell: (c: Row) => <Button label={t.applications.details} size="sm" href={`/etudiant/candidatures/${c.id}`} />},
  ];
  return (
    <VStack gap={5}>
      <PageHeader title={t.applications.title} description={t.applications.text} />
      <Loaded
        state={apps}
        empty={{when: d => !d.length, title: t.applications.noneTitle, description: t.applications.noneText, actions: <Button label={t.nav.recommendations} href="/etudiant/recommandations" />}}>
        {list => (
          <Card padding={0}>
            <ResponsiveTable data={list} columns={columns} idKey="id" hasHover />
          </Card>
        )}
      </Loaded>
    </VStack>
  );
}
