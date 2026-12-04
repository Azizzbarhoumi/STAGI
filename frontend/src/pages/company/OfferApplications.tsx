import {useState} from 'react';
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Table} from '@astryxdesign/core/Table';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Selector} from '@astryxdesign/core/Selector';
import {Switch} from '@astryxdesign/core/Switch';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {applicationStatus, scoreLevel} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {AiUnavailableBanner, EmptyState, ErrorBanner, Loading} from '../../components/States';

type Application = Schemas['CandidatureEntrepriseOut'];
const MIN_SCORES = ['', '40', '60', '70'];
const SHORTLISTED = ['preselectionnee', 'entretien', 'acceptee'];

function ScoreCell({score}: {score: number | null | undefined}) {
  if (score == null) return <Text color="secondary">–</Text>;
  const level = scoreLevel(score);
  return (
    <HStack gap={2} vAlign="center">
      <Text weight="semibold" hasTabularNumbers>
        {String(Math.round(score))}
      </Text>
      <Badge label={level.label} variant={level.tone} />
    </HStack>
  );
}

export default function OfferApplicationsPage() {
  const id = Number(useParams().id);
  const offer = useApi(() => call(api.GET('/entreprise/offres/{offre_id}', {params: {path: {offre_id: id}}})), [id]);
  const apps = useApi(() => call(api.GET('/entreprise/offres/{offre_id}/candidatures', {params: {path: {offre_id: id}}})), [id]);
  const [q, setQ] = useState('');
  const [minScore, setMinScore] = useState('');
  const [shortlistedOnly, setShortlistedOnly] = useState(false);

  const needle = q.trim().toLowerCase();
  const rows = (apps.data ?? []).filter(a => {
    const e = a.etudiant;
    if (needle && ![`${e.prenom} ${e.nom}`, e.email, e.universite ?? ''].some(v => v.toLowerCase().includes(needle))) return false;
    if (minScore && (a.score_matching ?? -1) < Number(minScore)) return false;
    if (shortlistedOnly && !SHORTLISTED.includes(a.statut)) return false;
    return true;
  });

  const columns = [
    {key: 'rang', header: '#', renderCell: (a: Application) => (a.rang ? String(a.rang) : '–')},
    {
      key: 'candidate',
      header: t.company.candidate,
      renderCell: (a: Application) => (
        <VStack gap={0.5}>
          <Link href={`/company/applications/${a.id}`} weight="medium">{`${a.etudiant.prenom} ${a.etudiant.nom}`}</Link>
          <Text type="supporting" color="secondary">
            {[a.etudiant.universite, a.etudiant.niveau_etude].filter(Boolean).join(' · ') || a.etudiant.email}
          </Text>
        </VStack>
      ),
    },
    {key: 'score', header: t.company.match, renderCell: (a: Application) => <ScoreCell score={a.score_matching} />},
    {key: 'ats', header: t.company.ats, renderCell: (a: Application) => <ScoreCell score={a.score_ats} />},
    {key: 'statut', header: t.company.status, renderCell: (a: Application) => <StatusBadge status={applicationStatus(a.statut)} />},
    {key: 'date', header: t.applications.sentLabel, renderCell: (a: Application) => formatDateTime(a.date_depot)},
    {
      key: 'open',
      header: '',
      renderCell: (a: Application) => <Button label={t.company.open} size="sm" href={`/company/applications/${a.id}`} />,
    },
  ];

  let body;
  if (apps.isLoading && !apps.data) body = <Loading />;
  else if (apps.error) body = <ErrorBanner error={apps.error} onRetry={() => void apps.reload()} />;
  else if (!apps.data?.length) body = <EmptyState title={t.company.noApplicationsTitle} description={t.company.noApplicationsText} />;
  else
    body = (
      <VStack gap={4}>
        <AiUnavailableBanner ia={apps.data.find(a => !a.ia.disponible)?.ia} />
        <HStack gap={4} vAlign="end" wrap="wrap">
          <TextInput
            label={t.company.searchCandidates}
            value={q}
            onChange={setQ}
            placeholder={t.company.searchCandidatesPlaceholder}
            startIcon="search"
            hasClear
            width={340}
          />
          <Selector
            label={t.company.minScore}
            value={minScore}
            onChange={v => setMinScore(v ?? '')}
            options={MIN_SCORES.map(s => ({value: s, label: s ? t.company.atLeast(s) : t.company.anyScore}))}
            width={200}
          />
          <Switch label={t.company.shortlistedOnly} value={shortlistedOnly} onChange={setShortlistedOnly} />
        </HStack>
        <Card padding={0}>
          <Table data={rows} columns={columns} idKey="id" hasHover emptyState={<EmptyState title={t.company.noMatchTitle} />} />
        </Card>
      </VStack>
    );

  return (
    <VStack gap={5}>
      <PageHeader
        title={offer.data ? t.company.rankedTitle(offer.data.titre) : t.company.applications}
        description={t.company.rankedText}
        actions={<Button label={t.common.back} variant="ghost" href="/company/offers" />}
      />
      {body}
    </VStack>
  );
}
