import {useMemo, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Table} from '@astryxdesign/core/Table';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Selector} from '@astryxdesign/core/Selector';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useDebounced} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {SkillChip} from '../../components/SkillChip';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

type Offer = Schemas['OffreOut'];
const ANY = '';
const DURATIONS = [3, 4, 6];

export default function AllOffersPage() {
  const [q, setQ] = useState('');
  const [city, setCity] = useState(ANY);
  const [skill, setSkill] = useState(ANY);
  const [maxMonths, setMaxMonths] = useState(ANY);
  const query = useDebounced(q.trim());

  // every published offer once, for the city list; then the filtered list from the server
  const all = useApi(() => call(api.GET('/offres')));
  const skills = useApi(() => call(api.GET('/offres/competences')));
  const filtered = useApi(
    () =>
      call(
        api.GET('/offres', {
          params: {query: {q: query || undefined, ville: city || undefined, competence: skill || undefined}},
        }),
      ),
    [query, city, skill],
  );

  const cities = useMemo(() => [...new Set((all.data ?? []).map(o => o.ville))].sort(), [all.data]);
  const rows = (filtered.data ?? []).filter(o => !maxMonths || o.duree <= Number(maxMonths));

  const columns = [
    {
      key: 'titre',
      header: t.company.columns.title,
      renderCell: (o: Offer) => (
        <VStack gap={0.5}>
          <Link href={`/student/offers/${o.id}`}>{o.titre}</Link>
          <Text type="supporting" color="secondary">
            {o.entreprise.nom}
          </Text>
        </VStack>
      ),
    },
    {key: 'ville', header: t.offers.city},
    {key: 'duree', header: t.offers.duration, renderCell: (o: Offer) => t.common.months(o.duree)},
    {
      key: 'competences',
      header: t.offers.requiredSkills,
      renderCell: (o: Offer) => (
        <HStack gap={1} wrap="wrap">
          {o.competences.map(s => (
            <SkillChip key={s} label={s} />
          ))}
        </HStack>
      ),
    },
    {key: 'date_limite', header: t.company.columns.deadline, renderCell: (o: Offer) => formatDate(o.date_limite) || t.common.none},
  ];

  let body;
  if (filtered.isLoading && !filtered.data) body = <Loading />;
  else if (filtered.error) body = <ErrorBanner error={filtered.error} onRetry={() => void filtered.reload()} />;
  else
    body = (
      <Card padding={0}>
        <Table
          data={rows}
          columns={columns}
          idKey="id"
          hasHover
          emptyState={<EmptyState title={t.offers.emptyTitle} description={t.offers.emptyText} />}
        />
      </Card>
    );

  return (
    <VStack gap={5}>
      <PageHeader title={t.offers.allTitle} description={t.offers.allText} />
      <HStack gap={3} vAlign="end" wrap="wrap">
        <TextInput
          label={t.offers.searchLabel}
          value={q}
          onChange={setQ}
          placeholder={t.offers.searchPlaceholder}
          startIcon="search"
          hasClear
          width={360}
        />
        <Selector
          label={t.offers.city}
          value={city}
          onChange={v => setCity(v ?? ANY)}
          options={[{value: ANY, label: t.offers.anyCity}, ...cities.map(c => ({value: c, label: c}))]}
          width={200}
        />
        <Selector
          label={t.offers.skill}
          value={skill}
          hasSearch
          onChange={v => setSkill(v ?? ANY)}
          options={[{value: ANY, label: t.offers.anySkill}, ...(skills.data ?? []).map(s => ({value: s, label: s}))]}
          width={220}
        />
        <Selector
          label={t.offers.duration}
          value={maxMonths}
          onChange={v => setMaxMonths(v ?? ANY)}
          options={[{value: ANY, label: t.offers.anyDuration}, ...DURATIONS.map(n => ({value: String(n), label: t.offers.upTo(n)}))]}
          width={200}
        />
      </HStack>
      {body}
    </VStack>
  );
}
