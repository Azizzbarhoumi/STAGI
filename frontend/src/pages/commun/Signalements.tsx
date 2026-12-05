/** CU28 Signaler un contenu ou un compte: the reports of the user and the administrator's decision. */
import {VStack} from '@astryxdesign/core/VStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {CIBLE_SIGNALEMENT, signalementStatut} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {Loaded} from '../../components/States';

type S = Schemas['SignalementOut'];

export const reportColumns = () => [
  {
    key: 'cible',
    header: t.reports.target,
    renderCell: (s: S) => (
      <VStack gap={0.5}>
        <Text weight="semibold">{s.cible_libelle}</Text>
        <Text type="supporting" color="secondary">
          {CIBLE_SIGNALEMENT[s.cible_type] ?? s.cible_type}
        </Text>
      </VStack>
    ),
  },
  {key: 'motif', header: t.reports.reason, renderCell: (s: S) => <Text maxLines={3}>{s.motif}</Text>},
  {key: 'date', header: t.reports.date, renderCell: (s: S) => formatDateTime(s.date_signalement)},
  {key: 'statut', header: t.org.status, renderCell: (s: S) => <StatusBadge status={signalementStatut(s.statut)} />},
  {key: 'decision', header: t.reports.decision, renderCell: (s: S) => <Text color={s.decision ? undefined : 'secondary'}>{s.decision ?? '–'}</Text>},
];

export default function SignalementsPage() {
  const list = useApi(() => call(api.GET('/signalements')));
  return (
    <VStack gap={5}>
      <PageHeader title={t.reports.title} description={t.reports.text} />
      <Loaded state={list} empty={{when: d => !d.length, title: t.reports.noneTitle, description: t.reports.noneText}}>
        {rows => (
          <Card padding={0}>
            <ResponsiveTable data={rows} columns={reportColumns()} idKey="id" />
          </Card>
        )}
      </Loaded>
    </VStack>
  );
}
